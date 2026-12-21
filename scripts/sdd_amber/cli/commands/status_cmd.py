"""``status``."""
from __future__ import annotations

import argparse

from sdd_amber.cli.registry import CommandError, Outcome, command
from sdd_amber.machine import jsonio
from sdd_amber.status import collect as collect_mod, document, render, writer


def _status_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--area", default=None, help="show the details of one area or layer")
    parser.add_argument("--run-tests", action="store_true", help="run the trusted test command and report failing rules")
    parser.add_argument("--write", action="store_true", help="only rewrite .amber/status.json")


@command("status", help="show where things stand; --write refreshes .amber/status.json", configure=_status_args)
def status_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    if args.area and args.area not in bp.specs:
        raise CommandError("unknown-area", "no area or layer named %r" % args.area, "area:" + args.area, exit_code=1)
    if args.write:
        data = collect_mod.collect(bp)
        doc = document.build_document(data)
        from sdd_amber.platform.fsio import atomic_write_text
        atomic_write_text(writer.status_path(bp.root), jsonio.dumps(doc))
        return Outcome(0, "wrote .amber/status.json", doc)
    data = collect_mod.collect(bp, run_test_command=args.run_tests, area=args.area)
    exit_code = 0
    if args.run_tests:
        if data["tests"]["unverified"]:
            exit_code = 3
        elif data["tests"]["failing"]:
            exit_code = 1
    return Outcome(exit_code, render.render(data, args.area), document.build_detailed(data))
