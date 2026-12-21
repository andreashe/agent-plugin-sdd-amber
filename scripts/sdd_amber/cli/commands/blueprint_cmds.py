"""``validate``, ``index``, ``decision new|show|renumber``."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Optional

from sdd_amber.blueprint import decision_ops, index as index_mod, validate as validate_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.machine import jsonio, refs
from sdd_amber.platform.fsio import read_text_lf


# --- validate -------------------------------------------------------------------------------------------

def _line(issue: validate_mod.Issue) -> str:
    where = ""
    if issue.path:
        where = " (%s%s)" % (issue.path, ":%d" % issue.line if issue.line else "")
    return "%s [%s] %s%s" % (issue.severity, issue.code, issue.message, where)


@command("validate", help="check the blueprint for errors and warnings (exit 1 on errors)", blueprint="folder")
def validate_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    issues = validate_mod.validate(bp)
    errors, warnings = validate_mod.errors_of(issues), validate_mod.warnings_of(issues)
    passed = not errors
    lines = ["validate: %s (%d errors, %d warnings)" % ("ok" if passed else "FAILED", len(errors), len(warnings))]
    lines += [_line(issue) for issue in errors + warnings]
    data = jsonio.document("validate", {
        "result": "pass" if passed else "fail",
        "counts": {"errors": len(errors), "warnings": len(warnings)},
        "errors": [issue.to_json() for issue in errors],
        "warnings": [issue.to_json() for issue in warnings]})
    return Outcome(0 if passed else 1, "\n".join(lines), data)


# --- index ----------------------------------------------------------------------------------------------

def _index_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--dry-run", action="store_true", help="only list the files that would change")
    parser.add_argument("--check", action="store_true", help="exit 1 when a generated file is stale; change nothing")


@command("index", help="regenerate decision indexes, audit index and the generated README block",
         configure=_index_args, changes=True)
def index_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    if args.dry_run or args.check:
        stale = index_mod.stale_files(bp)
        text = ("generated files are up to date" if not stale else
                "would change:\n" + "".join("  %s\n" % path for path in stale))
        data = result_document("index", [], "stale" if stale else "ok", dryRun=True, wouldChange=stale)
        return Outcome(1 if (args.check and stale) else 0, text, data)
    changed = index_mod.regenerate(bp)
    return Outcome(0, "generated files are up to date" if not changed else "regenerated %d file(s)" % len(changed),
                   result_document("index", changed), changed)


# --- decision -------------------------------------------------------------------------------------------

def _split(value: Optional[str]) -> List[str]:
    return [part.strip() for part in (value or "").replace(" ", ",").split(",") if part.strip()]


def _new_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--area", help="area or layer the decision lives in (when no --rules is given)")
    parser.add_argument("--title", required=True)
    parser.add_argument("--origin", choices=["user", "ai"], default="ai")
    parser.add_argument("--status", choices=["accepted", "shortcut", "rejected"], default="accepted")
    parser.add_argument("--supersedes", default="", help="decision IDs, comma-separated")
    parser.add_argument("--rules", default="", help="rule IDs, comma-separated")


def _wrap(function):
    try:
        return function()
    except decision_ops.DecisionError as exc:
        raise CommandError(exc.code, exc.message, exc.ref, exit_code=1)


@command("decision new", help="allocate the next decision ID and create the record", configure=_new_args, changes=True)
def decision_new(ctx, args) -> Outcome:
    bp = ctx.blueprint
    path, changed = _wrap(lambda: decision_ops.new_decision(
        bp, args.area, args.title, args.origin, args.status, _split(args.supersedes), _split(args.rules)))
    rel = bp.rel(path)
    decision_id = path.name.split("-", 1)[0]
    data = result_document("decision new", changed, decision=refs.ref_object("decision:" + decision_id, rel))
    return Outcome(0, "created %s\nfill in Context, Decision, Consequences and Alternatives considered" % rel,
                   data, changed)


def _show_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("id", help="decision ID, e.g. D00003")


@command("decision show", help="print the path and content of a decision record", configure=_show_args)
def decision_show(ctx, args) -> Outcome:
    bp = ctx.blueprint
    records = decision_ops.find_decisions(bp, args.id)
    if not records:
        raise CommandError("unknown-decision", "no decision record %s" % args.id, "decision:" + args.id, exit_code=1)
    lines = []
    docs = []
    for record in records:
        rel = bp.rel(record.path)
        lines.append("path: %s\n\n%s" % (rel, record.text.rstrip("\n")))
        docs.append({"id": record.effective_id, "title": record.title, "path": rel, "status": record.status,
                     "date": record.date, "version": record.version, "origin": record.origin,
                     "supersedes": record.supersedes, "rules": record.rules, "sections": record.sections})
    data = jsonio.document("decision", docs[0])
    if len(docs) > 1:
        data["duplicates"] = docs[1:]
    return Outcome(0, "\n\n".join(lines), data)


def _renumber_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("id", help="decision ID to renumber (must be unreleased)")
    parser.add_argument("--path", default=None, help="the record to renumber when the ID is used twice")


@command("decision renumber", help="give an unreleased record the next free ID and update all references",
         configure=_renumber_args, changes=True)
def decision_renumber(ctx, args) -> Outcome:
    bp = ctx.blueprint
    only = Path(ctx.cwd) / args.path if args.path else None
    new_id, changed, review = _wrap(lambda: decision_ops.renumber(bp, args.id, only))
    text = "%s is now %s" % (args.id, new_id)
    if review:
        text += "\nreferences to %s in these files were left unchanged; check them by hand:\n%s" % (
            args.id, "".join("  %s\n" % path for path in review))
    data = result_document("decision renumber", changed, **{"from": args.id, "to": new_id, "review": review})
    return Outcome(0, text, data, changed)
