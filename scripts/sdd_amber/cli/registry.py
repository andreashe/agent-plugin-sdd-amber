"""Subcommand registry: the data types a command is built from.

A command is a function ``run(ctx, args) -> Outcome`` registered with :func:`command`::

    from sdd_amber.cli.registry import command, Outcome

    def _configure(parser):
        parser.add_argument("--area")

    @command("thing do", help="One line.", configure=_configure, changes=True)
    def thing_do(ctx, args):
        return Outcome(text="done", data={...}, changed=["file", ...])

``name`` may have two words (``"decision new"``); the first word becomes a command group.
Every command gets ``--json`` automatically.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from sdd_amber.machine import jsonio

REGISTRY = {}  # type: Dict[str, "Command"]

EXIT_PASS, EXIT_FAIL, EXIT_CANNOT_RUN, EXIT_UNVERIFIED = 0, 1, 2, 3


class CommandError(Exception):
    """A command that cannot do what was asked. ``exit_code`` 2 = could not run, 1 = checked and failed."""

    def __init__(self, code: str, message: str, ref: Optional[str] = None, exit_code: int = EXIT_CANNOT_RUN) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.ref = ref
        self.exit_code = exit_code


class Outcome:
    """What a command returns.

    ``text``: human output. ``data``: the JSON document printed with ``--json`` (``None`` -> a generic
    command result is built). ``changed``: paths (relative to the project root) of changed files; a
    non-empty list makes the dispatcher print them, append to the change log and refresh ``status.json``.
    """

    def __init__(self, exit_code: int = EXIT_PASS, text: str = "", data: Optional[Dict[str, Any]] = None,
                 changed: Optional[List[str]] = None, result: Optional[str] = None) -> None:
        self.exit_code = exit_code
        self.text = text
        self.data = data
        self.changed = list(changed or [])
        self.result = result


class Command:
    def __init__(self, name: str, help: str, run: Callable[..., Outcome], configure: Optional[Callable[..., None]],
                 blueprint: str, changes: bool, raw: bool) -> None:
        self.name = name
        self.help = help
        self.run = run
        self.configure = configure
        self.blueprint = blueprint   # "required" | "folder" | "optional" | "none"
        self.changes = changes
        self.raw = raw


def command(name: str, help: str, configure: Optional[Callable[..., None]] = None, blueprint: str = "required",
            changes: bool = False, raw: bool = False) -> Callable[[Callable[..., Outcome]], Callable[..., Outcome]]:
    """Register a subcommand.

    * ``blueprint``: ``"required"`` (exit 2 with an error when there is no blueprint), ``"folder"`` (like required,
      but a bare ``.amber/`` folder without ``amber.json`` counts: ``validate``, ``init-blueprint``),
      ``"optional"`` (``ctx.root`` may be ``None``) or ``"none"``.
    * ``changes``: the command may change blueprint files: changed files are logged and ``status.json`` is refreshed.
    * ``raw``: hook subcommands (B10): the command prints its own protocol output through ``Outcome.text``, never an
      error document, and any exception ends with exit code 0.
    """
    def decorator(function: Callable[..., Outcome]) -> Callable[..., Outcome]:
        register(Command(name, help, function, configure, blueprint, changes, raw))
        return function
    return decorator


def register(cmd: Command) -> None:
    REGISTRY[cmd.name] = cmd


def result_document(name: str, changed: List[str], result: str = "ok", **extra: Any) -> Dict[str, Any]:
    """The generic ``sdd-amber/command-result`` document of commands that change files."""
    body = {"command": name, "result": result, "changed": list(changed)}  # type: Dict[str, Any]
    body.update(extra)
    return jsonio.document("command-result", body)
