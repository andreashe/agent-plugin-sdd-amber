"""Request and response documents of the integration: building, validating, error documents.

Validation uses the plugin's own minimal validator (``sdd_amber.machine.validator``), found through
``SDD_AMBER_PLUGIN`` (default ``/opt/sdd-amber``), so the example needs no JSON Schema library.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REQUEST, RESPONSE = "sdd-amber/agentcore-request", "sdd-amber/agentcore-response"


def plugin_root() -> Path:
    return Path(os.environ.get("SDD_AMBER_PLUGIN", "/opt/sdd-amber"))


def _validator():
    scripts = str(plugin_root() / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from sdd_amber.machine import validator
    return validator


def _check(value, schema_file: str, plugin_schema: str = ""):
    validator = _validator()
    if plugin_schema:
        return validator.validate_named(value, plugin_schema)
    schema = json.loads((HERE / "schemas" / schema_file).read_text(encoding="utf-8"))
    return validator.validate(value, schema, schema)


def validate_request(payload) -> list:
    if not isinstance(payload, dict):
        return ["$: the request must be a JSON object"]
    return _check(payload, "agentcore-request.schema.json")


def validate_answers(skill: str, answers) -> list:
    return _check(answers, "", "answers-" + skill)


def error_document(code: str, message: str, ref=None) -> dict:
    return {"schema": "sdd-amber/error", "schemaVersion": 1,
            "error": {"code": code, "message": message, "ref": ref}}


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def build_response(action: str, ok: bool, result=None, error=None, root=None, workspace=None) -> dict:
    """Every response carries status.json and progress.json, so the caller sees ``nextAction``."""
    root = Path(root) if root else None
    return {
        "schema": RESPONSE, "schemaVersion": 1, "action": action, "ok": bool(ok),
        "result": result,
        "status": read_json(root / ".amber" / "status.json") if root else None,
        "progress": read_json(root / ".amber" / "progress.json") if root else None,
        "workspace": workspace, "error": error,
    }


def finish(response: dict) -> dict:
    """Last line of defence: a response that does not match its own schema becomes an error response."""
    problems = _check(response, "agentcore-response.schema.json")
    if not problems:
        return response
    response.update(ok=False, result=None, error=error_document("bad-response", "; ".join(problems[:5])))
    return response
