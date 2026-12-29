"""Entry point of ``sdd-amber hook <name>``.

Reads the hook input (JSON on stdin), finds the blueprint, runs the hook and prints its output. Every path that is
not a decision of the hook ends quietly: no blueprint, a broken or too new ``amber.json`` -> exit 0 without output; an
internal error -> exit 1 with one line on stderr (never exit code 2, rule hooks-3).
"""
from __future__ import annotations

import importlib
import os
import sys
from typing import Callable, Dict, List, Optional

from sdd_amber.hooks import common

HOOKS = {"session-start": "session_start", "pre-tool": "pre_tool", "post-edit": "post_edit", "stop": "stop"}


class Result:
    def __init__(self, exit_code: int = 0, stdout: str = "", stderr: str = "") -> None:
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = stderr
        self.root = None   # the blueprint the hook worked on


def execute(name: str, stdin_text: str, env: Optional[Dict[str, str]] = None, cwd: Optional[str] = None) -> Result:
    """Run one hook and return what to print. Never raises."""
    environment = dict(os.environ) if env is None else env
    try:
        if name not in HOOKS:
            return Result(1, "", "sdd-amber: unknown hook '%s'\n" % name)
        hook_input = common.HookInput(stdin_text)
        root = common.find_root(hook_input, environment, cwd or os.getcwd())
        if root is None:
            return Result()
        config = common.load_config(root)
        if config is None:
            return Result()
        module = importlib.import_module("sdd_amber.hooks." + HOOKS[name])
        output = module.run(root, config, hook_input)  # type: ignore[attr-defined]
        result = Result(0, common.clip(output) if output else "")
        result.root = root
        return result
    except Exception as exc:  # a hook must never break a session
        return Result(1, "", "sdd-amber hook %s: internal error: %s: %s\n" % (name, type(exc).__name__, exc))


def read_stdin() -> str:
    stream = sys.stdin
    if stream is None:
        return ""
    try:
        if stream.isatty():
            return ""
    except (AttributeError, ValueError):
        pass
    try:
        buffer = getattr(stream, "buffer", None)
        if buffer is not None:
            return buffer.read().decode("utf-8-sig", errors="replace")
        return stream.read()
    except (OSError, ValueError):
        return ""


def emit(result: Result) -> int:
    """Write the result with UTF-8 bytes (no console code page surprises). The exit code is 0 or 1, never 2."""
    if result.stdout:
        _write(sys.stdout, result.stdout)
    if result.stderr:
        _write(sys.stderr, result.stderr)
    return 1 if result.exit_code not in (0,) else 0


def _write(stream, text: str) -> None:
    try:
        buffer = getattr(stream, "buffer", None)
        if buffer is not None:
            buffer.write(text.encode("utf-8"))
            buffer.flush()
        else:
            stream.write(text)
            stream.flush()
    except (OSError, ValueError):
        pass


def main(args: List[str]) -> int:
    """``sdd-amber hook <name>``; the fast route of ``__main__`` (no command registry, no argument parser)."""
    name = args[0] if args else ""
    result = execute(name, read_stdin())
    code = emit(result)
    if result.root is not None and name != "pre-tool":   # the guard runs before every tool call and changes nothing
        from sdd_amber.notify import publish
        publish.after_change(result.root, publish.HOOK_SECONDS)
    return code
