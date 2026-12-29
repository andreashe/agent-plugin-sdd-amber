"""Subcommand ``changelog`` (section 5.7, 8.4)."""
from __future__ import annotations

import argparse
from typing import List

from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.machine import jsonio
from sdd_amber.release import changelog


def _args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--apply", metavar="VERSION", default=None,
                        help="stamp VERSION into the unreleased rules and decisions and into amber.json")
    parser.add_argument("--accept-open", metavar="REQUIREMENTS", default="",
                        help="your decision as the user: release although these requirements (E00005.R2,...) are not "
                             "proven; with --apply")


@command("changelog", help="collect the unreleased changes and propose a version; --apply <version> stamps it",
         configure=_args, changes=True)
def changelog_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    accepted = [part.upper() for part in args.accept_open.replace(" ", ",").split(",") if part]
    if accepted and not args.apply:
        raise CommandError("usage", "--accept-open belongs to --apply")
    if args.apply:
        try:
            changed = changelog.apply_version(bp, args.apply, accepted)
        except changelog.ChangelogError as exc:
            raise CommandError(exc.code, exc.message, exc.ref, exit_code=1)
        doc = result_document("changelog", changed, version=args.apply)
        return Outcome(0, "released %s: Since and Version lines stamped, indexes regenerated, projectVersion set" % args.apply,
                       doc, changed=changed)
    data = changelog.collect(bp)
    proposed = data["proposed"]
    lines = ["current version %s; proposed %s (%s): %s" % (data["projectVersion"], proposed["version"], proposed["bump"],
                                                           "; ".join(proposed["reasons"])),
             "added: %d, removed: %d, decisions: %d, features: %d, planned (not released): %d" % (
                 len(data["added"]), len(data["removed"]), len(data["decisions"]), len(data["features"]),
                 data["plannedRules"])]
    proof = data["coverage"]
    lines.append("requirements of these features: %d proven, %d open, %d accepted" % (
        proof["proven"], proof["open"], proof["accepted"]))
    if data["blocked"]:
        lines.append("RELEASE STOPS: " + data["blockedReason"])
    return Outcome(1 if data["blocked"] else 0, "\n".join(lines), jsonio.document("changelog", data))
