"""Subcommands ``get``, ``export`` and ``last-run`` (section 8.6)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.machine import export as export_mod, get as get_mod, jsonio, lastrun, refs
from sdd_amber.platform.fsio import read_text_lf


def _get_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("ref", help="a reference such as rule:fees-7, decision:D00003 or file:.amber/amber.json:3")


@command("get", help="resolve a reference (rule:, decision:, event:, ...) to its location and parsed data",
         configure=_get_args)
def get_command(ctx, args) -> Outcome:
    try:
        item = get_mod.resolve(ctx.blueprint, args.ref)
    except get_mod.GetError as exc:
        raise CommandError(exc.code, exc.message, exc.ref, exit_code=1)
    where = item.path or "-"
    if item.line:
        where += ":%d" % item.line
    text = "%s (%s)\n%s\n%s" % (item.ref, item.kind, where, json.dumps(item.data, indent=2, ensure_ascii=False))
    return Outcome(0, text, item.document())


@command("export", help="the whole blueprint as one JSON document with all reference links")
def export_command(ctx, args) -> Outcome:
    document = export_mod.build(ctx.blueprint)
    counts = ", ".join("%d %s" % (len(document[key]), key) for key in (
        "areas", "layers", "rules", "rationale", "decisions", "events", "requirements", "questions", "comparisons"))
    return Outcome(0, "export: %s, %d links (use --json for the document)" % (counts, len(document["links"])), document)


# --- last-run -------------------------------------------------------------------------------------------

RESULTS = ("ok", "partial", "blocked", "stopped")


def _last_run_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--skill", dest="run_skill", required=True, help="skill name, e.g. resolve")
    parser.add_argument("--result", required=True, choices=list(RESULTS))
    parser.add_argument("--summary", default=None, help="the summary text")
    parser.add_argument("--summary-file", default=None, help="read the summary from this file")
    parser.add_argument("--changed", nargs="*", default=[], help="references of everything created or changed, as kind:id (area:x, file:path, rule:x-1, decision:D00001, event:E00001)")
    parser.add_argument("--questions", nargs="*", default=[], help="references of the questions asked")
    parser.add_argument("--started-at", default=None, help="ISO 8601 start time (default: now)")


def _refs(values: List[str]) -> List[str]:
    found = []  # type: List[str]
    for value in values:
        for part in value.replace(",", " ").split():
            if ":" not in part and refs.guess_kind(part) is None:
                part = "file:" + part.replace("\\", "/")  # a plain path is a file reference (api-66)
            elif ":" not in part:
                part = "%s:%s" % (refs.guess_kind(part), part)  # a plain ID such as D00003 or E00001
            try:
                refs.parse(part)
            except refs.RefError as exc:
                raise CommandError("usage", "invalid reference %r: %s" % (part, exc))
            found.append(part)
    return found


@command("last-run", help="write .amber/.state/last-run/<skill>.json (every skill calls this at its end)",
         configure=_last_run_args)
def last_run_command(ctx, args) -> Outcome:
    if (args.summary is None) == (args.summary_file is None):
        raise CommandError("usage", "give exactly one of --summary and --summary-file")
    if args.summary_file is not None:
        path = Path(args.summary_file)
        path = path if path.is_absolute() else Path(ctx.cwd) / path
        if not path.is_file():
            raise CommandError("usage", "no such file: %s" % args.summary_file)
        summary = read_text_lf(path).strip()
    else:
        summary = args.summary.strip()
    skill = args.run_skill
    if not skill or "/" in skill or "\\" in skill or skill.startswith("."):
        raise CommandError("usage", "invalid skill name %r" % skill)
    bp = ctx.blueprint
    from sdd_amber.status import collect as collect_mod
    action = collect_mod.collect(bp)["nextAction"]
    started = args.started_at or jsonio.now_iso()
    try:
        written = lastrun.write_last_run(bp.root, skill, started, None, args.result, summary, _refs(args.changed),
                                         _refs(args.questions), action)
    except ValueError as exc:
        raise CommandError("usage", str(exc))
    rel = bp.rel(written)
    from sdd_amber.runs import skill_progress
    try:
        skill_progress.end(bp.root, skill, args.result, summary.split("\n")[0][:300])
    except (OSError, ValueError):
        pass
    from sdd_amber.status.writer import write_status_json
    write_status_json(bp.root)  # a skill ends with a fresh project status (section 8.6)
    data = result_document("last-run", [rel], file=rel, skill=skill)
    return Outcome(0, "wrote %s" % rel, data, [rel])
