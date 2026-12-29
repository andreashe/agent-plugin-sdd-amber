"""Command-line dispatcher of ``sdd-amber``.

How a subcommand is added (extension point for later blocks)
-----------------------------------------------------------
1. Write a module that registers commands with :func:`sdd_amber.cli.registry.command` (see that module's
   docstring). A command is ``run(ctx, args) -> Outcome``; ``ctx`` gives the blueprint root and a loaded
   :class:`~sdd_amber.blueprint.model.Blueprint`, ``Outcome`` carries exit code, text, JSON document and the
   list of changed files.
2. Put the module where the dispatcher finds it, with no other edit:

   * ``scripts/sdd_amber/cli/commands/<anything>.py`` or
   * ``scripts/sdd_amber/<package>/commands.py`` (for the module folders of D00057: ``inbox``, ``audit``,
     ``rebuild``, ``hooks``, ...).

   Both are imported when the program starts; importing registers the commands.
3. Dispatcher guarantees: ``--json`` on every command, error documents (``sdd-amber/error``) with ``--json``,
   exit codes of section 8.3, change log line and ``status.json`` refresh after commands that report changed files.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import os
import pkgutil
import sys
from pathlib import Path
from typing import List, Optional

from sdd_amber.blueprint import discovery
from sdd_amber.cli import registry
from sdd_amber.cli.context import Context
from sdd_amber.cli.registry import CommandError, Outcome
from sdd_amber.machine import jsonio
from sdd_amber.machine.log import append_error, append_log
from sdd_amber.notify.publish import after_change

_DISCOVERED = []


class UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        raise UsageError(message)


def discover_commands() -> None:
    """Import every command module (once)."""
    if _DISCOVERED:
        return
    _DISCOVERED.append(True)
    import sdd_amber
    import sdd_amber.cli.commands as commands_pkg
    for info in pkgutil.iter_modules(commands_pkg.__path__):
        importlib.import_module("sdd_amber.cli.commands." + info.name)
    for info in pkgutil.iter_modules(sdd_amber.__path__):
        if info.ispkg and info.name != "cli":
            name = "sdd_amber.%s.commands" % info.name
            if importlib.util.find_spec(name) is not None:
                importlib.import_module(name)


def build_parser() -> argparse.ArgumentParser:
    discover_commands()
    parser = _Parser(prog="sdd-amber", description="sdd-amber: keeps the what and why of a project in .amber/")
    parser.add_argument("-C", "--cwd", dest="cwd", default=None, help="start the blueprint search in this directory")
    parser.add_argument("--skill", dest="log_skill", default=None,
                        help="name of the calling skill, recorded in the change log")
    sub = parser.add_subparsers(dest="command_name", metavar="<command>", parser_class=_Parser)
    sub.required = True
    common = _Parser(add_help=False)
    common.add_argument("--json", action="store_true", help="machine-readable output")
    groups = {}
    for name in sorted(registry.REGISTRY):
        cmd = registry.REGISTRY[name]
        parts = name.split(" ")
        if len(parts) == 1:
            leaf = sub.add_parser(parts[0], help=cmd.help, parents=[common])
        else:
            if parts[0] not in groups:
                group = sub.add_parser(parts[0], help="%s ..." % parts[0])
                group_sub = group.add_subparsers(dest="subcommand_name", metavar="<subcommand>", parser_class=_Parser)
                group_sub.required = True
                groups[parts[0]] = group_sub
            leaf = groups[parts[0]].add_parser(parts[1], help=cmd.help, parents=[common])
        if cmd.configure:
            cmd.configure(leaf)
        leaf.set_defaults(_command=cmd)
    return parser


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass


def _print_error(json_mode: bool, code: str, message: str, ref: Optional[str]) -> None:
    if json_mode:
        sys.stdout.write(jsonio.dumps(jsonio.error_document(code, message, ref)))
    else:
        sys.stderr.write("sdd-amber: %s\n" % message)


def _refresh_status(root: Path) -> None:
    try:
        from sdd_amber.status.writer import write_status_json
        write_status_json(root)
    except Exception:  # status.json is a view; never fail the command because of it
        pass


# Commands that run project commands (tests, setup) for minutes: they take the write lock only around their own
# writes, so short commands and hooks do not wait for them (D00119).
LONG_COMMANDS = {"rules promote", "implement start", "implement next", "implement advance", "rebuild next",
                 "rebuild advance", "presets install", "arch metrics", "golden"}
# Commands that write state files without the ``changes`` flag.
STATE_WRITERS = {"last-run", "phase step", "preflight", "status", "lock-tests", "history-extract"}


def _needs_lock(cmd: registry.Command) -> bool:
    return not cmd.raw and cmd.name not in LONG_COMMANDS and (cmd.changes or cmd.name in STATE_WRITERS)


def run(argv: List[str], cwd: Optional[Path] = None) -> int:
    json_wanted = "--json" in argv
    try:
        parser = build_parser()
        args = parser.parse_args(argv)
    except UsageError as exc:
        _print_error(json_wanted, "usage", str(exc), None)
        return registry.EXIT_CANNOT_RUN
    except SystemExit as exc:  # --help
        return int(exc.code or 0)
    cmd = args._command
    start = Path(args.cwd) if args.cwd else (cwd or Path.cwd())
    if cmd.blueprint == "none":
        root = None
    else:
        root = discovery.find_amber_folder_root(start) if cmd.blueprint == "folder" else discovery.find_root(start)
    ctx = Context(Path(start), root, bool(args.json), args.log_skill or os.environ.get("SDD_AMBER_SKILL"))
    from sdd_amber.platform import locking
    locked = False
    try:
        if cmd.blueprint in ("required", "folder") and root is None:
            ctx.blueprint  # raises the no-blueprint error
        if root is not None and _needs_lock(cmd):
            try:
                locked = locking.acquire(root)
            except locking.LockTimeout as exc:
                raise CommandError("busy", "%s; try again" % exc, exit_code=registry.EXIT_CANNOT_RUN)
        outcome = cmd.run(ctx, args)
        code = _emit(ctx, cmd, outcome)
    except CommandError as exc:
        if cmd.raw:
            return 0
        _print_error(ctx.json, exc.code, exc.message, exc.ref)
        _log_failure(ctx, cmd, argv, exc.exit_code, "%s: %s" % (exc.code, exc.message))
        return exc.exit_code
    except Exception as exc:  # a bug must not look like a check result
        if cmd.raw:
            return 0
        _print_error(ctx.json, "internal-error", "%s: %s" % (type(exc).__name__, exc), None)
        _log_failure(ctx, cmd, argv, registry.EXIT_CANNOT_RUN, "internal-error: %s: %s" % (type(exc).__name__, exc))
        return registry.EXIT_CANNOT_RUN
    finally:
        if locked:
            locking.release(root)
        if not cmd.raw and not cmd.name.startswith("notify "):
            after_change(root)   # without the write lock: a slow receiver must not block other commands
    if code != 0 and not cmd.raw:
        _log_failure(ctx, cmd, argv, code, (outcome.text or outcome.result or "fail").strip().split("\n")[0])
    return code


def _log_failure(ctx: Context, cmd: registry.Command, argv: List[str], code: int, message: str) -> None:
    if ctx.root is not None:
        append_error(ctx.root, cmd.name, argv, code, message)


def _emit(ctx: Context, cmd: registry.Command, outcome: Outcome) -> int:
    if cmd.raw:
        if outcome.text:
            sys.stdout.write(outcome.text)
        return outcome.exit_code
    if ctx.json:
        data = outcome.data
        if data is None:
            data = registry.result_document(cmd.name, outcome.changed, outcome.result or (
                "ok" if outcome.exit_code == 0 else "fail"))
        sys.stdout.write(jsonio.dumps(data))
    else:
        text = outcome.text
        if outcome.changed:
            text = text.rstrip("\n") + ("\n" if text else "") + "changed files:\n" + "".join(
                "  %s\n" % path for path in outcome.changed)
        if text:
            sys.stdout.write(text if text.endswith("\n") else text + "\n")
    if outcome.changed and ctx.root is not None:
        try:
            append_log(ctx.root, cmd.name, ctx.skill, ["file:" + path for path in outcome.changed],
                       outcome.result or ("ok" if outcome.exit_code == 0 else "fail"))
        except OSError:
            pass
        if any(path.replace("\\", "/").startswith(".amber/inbox/") for path in outcome.changed) and (
                ctx.root / ".amber" / "inbox" / "status.json").is_file():
            # a command that moved or wrote inbox files keeps inbox/status.json current (status-31)
            from sdd_amber.inbox import status as inbox_status
            inbox_status.refresh(ctx.root)
        if cmd.name != "status":
            _refresh_status(ctx.root)
    return outcome.exit_code


def main(argv: Optional[List[str]] = None, cwd: Optional[Path] = None) -> int:
    """Program entry point; returns the exit code."""
    _configure_stdio()
    return run(list(sys.argv[1:] if argv is None else argv), cwd)
