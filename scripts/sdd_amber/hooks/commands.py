"""Registry entries of the hook subcommands (``sdd-amber hook <name>``). They exist for ``--help`` and for in-process
calls; the real route is :func:`sdd_amber.hooks.dispatch.main` from ``__main__``, which avoids loading the registry."""
from __future__ import annotations

import sys

from sdd_amber.cli.registry import Outcome, command
from sdd_amber.hooks import dispatch


def _hook(name: str):
    def run(ctx, args):
        result = dispatch.execute(name, dispatch.read_stdin(), cwd=str(ctx.cwd))
        if result.stderr:
            sys.stderr.write(result.stderr)
        return Outcome(exit_code=1 if result.exit_code else 0, text=result.stdout)
    return run


for _name, _help in (("session-start", "SessionStart hook: one status line for the context."),
                     ("pre-tool", "PreToolUse hook: the guard."),
                     ("post-edit", "PostToolUse hook: edit log, inbox status, lint on edit."),
                     ("stop", "Stop hook: did the blueprint keep up?")):
    command("hook " + _name, help=_help, blueprint="optional", raw=True)(_hook(_name))
