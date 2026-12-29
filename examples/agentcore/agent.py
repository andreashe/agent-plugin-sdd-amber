"""AgentCore entrypoint: validate the request, prepare the workspace, dispatch, answer with a valid response."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import actions
import contract
import workspace

log = logging.getLogger("sdd-amber")
_BUSY = actions.Busy()                       # one run per container; agent sessions map to one container each
_CLI = os.environ.get("SDD_AMBER_CLI", "/opt/sdd-amber/bin/sdd-amber")   # a JSON list or one path


def cli_prefix():
    return json.loads(_CLI) if _CLI.startswith("[") else [_CLI]


def handle(payload, session_id="default", busy=None, sdk_loader=actions.load_sdk, env=None):
    """Synchronous core of the entrypoint; returns a response that matches agentcore-response.schema.json."""
    action = payload.get("action") if isinstance(payload, dict) else None
    action = action if isinstance(action, str) else "?"
    problems = contract.validate_request(payload)
    if problems:
        error = contract.error_document("bad-request", "; ".join(problems[:5]))
        return contract.finish(contract.build_response(action, False, error=error))
    ws, root, result, error = None, None, None, None
    try:
        ws = workspace.prepare(session_id, payload.get("project"), env)
        root = ws.path
        cli = actions.Cli(cli_prefix(), root)
        workspace.record_session(session_id, cli)              # first: every notification names the session
        workspace.prepare_project(ws, cli, log.info)
        dispatcher = actions.Dispatcher(cli, root, busy or _BUSY, sdk_loader, publisher=lambda s: ws.publish(s, env))
        result = dispatcher.dispatch(action, payload.get("args") or {}, payload.get("answers"), payload.get("model"))
    except workspace.WorkspaceError as exc:
        error = contract.error_document(exc.code, exc.message)
    except actions.ActionError as exc:
        error = contract.error_document(exc.code, exc.message, exc.ref)
    except Exception as exc:                                   # never leak a traceback to the caller
        log.exception("action %s failed", action)
        error = contract.error_document("internal", type(exc).__name__ + ": " + str(exc)[:300])
    response = contract.build_response(action, error is None, result, error, root, ws.describe() if ws else None)
    return contract.finish(response)


def build_app():
    from bedrock_agentcore.runtime import BedrockAgentCoreApp      # imported late: tests run without it
    app = BedrockAgentCoreApp()
    _BUSY._register, _BUSY._release = app.add_async_task, app.complete_async_task   # /ping answers HealthyBusy

    @app.entrypoint
    async def invoke(payload, context=None):
        session = getattr(context, "session_id", None) or "default"
        return await asyncio.to_thread(handle, payload, session)   # the event loop (and /ping) stays free

    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    build_app().run()
