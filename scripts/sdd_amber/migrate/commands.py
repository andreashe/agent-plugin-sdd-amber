"""Subcommand ``migrate`` (section 5.8, 8.4)."""
from __future__ import annotations

import argparse

from sdd_amber.cli.registry import CommandError, Outcome, command
from sdd_amber.machine import jsonio
from sdd_amber.migrate import run as run_mod


def _args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--dry-run", action="store_true", help="print the planned changes and write nothing")


@command("migrate", help="migrate the blueprint format step by step (with backup) and refresh the rulebook's managed block",
         configure=_args, changes=True)
def migrate_command(ctx, args) -> Outcome:
    try:
        result = run_mod.run(ctx.blueprint, dry_run=args.dry_run)
    except run_mod.MigrateError as exc:
        raise CommandError(exc.code, exc.message, exit_code=exc.exit_code)
    lines = []
    if result["result"] == "current":
        lines.append("the blueprint is current (format %d, rulebook up to date)" % result["from"])
    else:
        lines.append("format %d -> %d%s" % (result["from"], result["to"], " [dry run]" if args.dry_run else ""))
    if result["backup"]:
        lines.append("backup: " + result["backup"])
    for step in result["steps"]:
        lines.append("step to format %d: %s" % (step["version"], step["status"]))
        lines += ["  " + change for change in step["changes"]]
    if result["readme"] == "outdated":
        lines.append("managed block of .amber/README.md: %s" % ("would be replaced" if args.dry_run else "replaced"))
    lines += ["note: " + note for note in result["notes"]]
    if result["noteFile"]:
        lines.append("questions for you: " + result["noteFile"])
    code = 1 if result["result"] == "blocked" else 0
    return Outcome(code, "\n".join(lines), jsonio.document("migrate", result), changed=result["changed"])
