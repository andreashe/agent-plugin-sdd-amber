"""``audit coverage`` and ``audit lines``: is every wish covered, built and proven?"""
from __future__ import annotations

import argparse
from pathlib import Path

from sdd_amber.audit import coverage, lines as wish_lines
from sdd_amber.cli.registry import CommandError, Outcome, command
from sdd_amber.inbox import ops
from sdd_amber.machine import jsonio
from sdd_amber.platform.testresults import run_tests


def _coverage_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--all", action="store_true", help="all features, not only those of the next release")
    parser.add_argument("--feature", default=None, help="only this feature event and its direct changes")
    parser.add_argument("--run-tests", action="store_true", help="run the test command and count failing tests as gaps")


@command("audit coverage", help="requirements of the next release: proven or not, and why; exit 0 all proven, 1 gaps",
         configure=_coverage_args)
def audit_coverage(ctx, args) -> Outcome:
    bp = ctx.blueprint
    feature = args.feature.upper() if args.feature else None
    if feature and not any(e.effective_id == feature for e in bp.events):
        raise CommandError("unknown-ref", "no event %s" % feature, "event:" + feature, exit_code=1)
    run = run_tests(bp.root, bp.config) if args.run_tests else None
    if run is not None and run.unverified:
        raise CommandError("tests-not-run", "the tests could not run: %s" % run.unverified, exit_code=3)
    document = coverage.build(bp, args.all, feature, run)
    text = []
    for item in document["features"]:
        rows = item["requirements"]
        good = len([row for row in rows if row["state"] != "open"])
        text.append("%s %s: %d of %d covered" % (item["event"], item["title"], good, len(rows)))
        text += ["  " + coverage.gap_line(row) for row in rows if row["state"] == "open"]
    counts = document["summary"]
    if not document["features"]:
        text.append("no feature has rules in the next release")
    text.append("requirements: %(proven)d proven, %(open)d open, %(accepted)d accepted, %(dropped)d dropped" % counts)
    return Outcome(0 if document["complete"] else 1, "\n".join(text), jsonio.document("audit-coverage", document))


def _lines_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("file", help="a note in .amber/inbox/")
    parser.add_argument("--settle", metavar="LINES", default=None,
                        help="line numbers that need no requirement, e.g. 3-5,8 (with --reason)")
    parser.add_argument("--reason", default=None, help="why these lines need no requirement, in new words")
    parser.add_argument("--exit-zero", action="store_true", help="exit 0 also when there are gaps (for skills)")


@command("audit lines", help="is every line of a wish covered by a requirement or a reason, and confirmed? "
         "exit 0 yes, 1 gaps", configure=_lines_args, changes=True)
def audit_lines(ctx, args) -> Outcome:
    bp = ctx.blueprint
    try:
        path = ops.resolve_inbox_file(bp, args.file, Path(ctx.cwd))
    except ops.InboxError as exc:
        raise CommandError(exc.code, exc.message, exc.ref, exit_code=1)
    if (args.settle is None) != (args.reason is None) or (args.reason is not None and not args.reason.strip()):
        raise CommandError("usage", "--settle and --reason belong together")
    if args.settle is not None:
        try:
            numbers = wish_lines.parse_numbers(args.settle)
        except ValueError as exc:
            raise CommandError("usage", str(exc))
        known = [row["line"] for row in wish_lines.report(bp, path)["lines"]]
        if not set(numbers) & set(known):
            raise CommandError("audit-line", "%s has no content in line %s" % (path.name, args.settle), exit_code=1)
        wish_lines.settle(bp.root, path, [n for n in numbers if n in known], " ".join(args.reason.split()))
    document = wish_lines.report(bp, path)
    text = ["line %d: %s%s" % (row["line"], row["state"], " (%s)" % (", ".join(row["requirements"]) or row["reason"])
                               if row["requirements"] or row["reason"] else "") for row in document["lines"]]
    if document["checkProblem"]:
        text.append(document["checkProblem"])
    text.append("%s: %s" % (path.name, "every line is covered and confirmed" if document["complete"]
                            else wish_lines.gap_text(document)))
    return Outcome(0 if document["complete"] or not document["required"] or args.exit_zero else 1, "\n".join(text),
                   jsonio.document("audit-lines", document))
