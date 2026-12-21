"""Subcommands ``arch new|metrics|score|record|status`` (sections 5.11, 6.2.2, 8.4).

Every command prints the next action for the skill (``next``) so the architect skill can be driven by the state
alone. Exit codes: 0 done / continue; 1 refused or the step failed (repair, rejected score file, blocked);
2 could not run.
"""
from __future__ import annotations

import argparse
from typing import Any, Dict, List

from sdd_amber.arch import flow, state as st
from sdd_amber.arch.state import ArchError
from sdd_amber.cli.registry import CommandError, Outcome, command
from sdd_amber.machine import jsonio


def _error(exc: ArchError) -> CommandError:
    return CommandError(exc.code, exc.message, exc.ref, exit_code=exc.exit_code)


def _next_text(action: Dict[str, Any]) -> List[str]:
    kind = action["action"]
    if kind in ("design", "repair"):
        lines = ["next: start %s (model %s, mode comparison%s) for %s, then `%s`" % (
            action["agent"], action["model"] or "inherit", ", repair" if kind == "repair" else "", action["folder"],
            action["then"])]
        lines += ["  problem: %s" % p for p in action.get("problems") or [] if p]
        return lines
    if kind == "judge":
        lines = []
        for item in action["pending"]:
            lines.append("next: start %s (model %s) for pass %d, order %s, output %s%s" % (
                item["agent"], item["model"] or "inherit", item["pass"], ", ".join(item["order"]), item["output"],
                " (re-run)" if item["rerun"] else ""))
        lines.append("then: `%s`" % action["then"])
        return lines
    if kind == "record":
        return ["next: `%s`" % action["then"]]
    if kind == "done":
        return ["done: winner %s, decision %s (%s), event %s" % (action["winner"], action["decision"],
                                                                  action["decisionPath"], action["event"])]
    return ["blocked: %s" % (action.get("reason") or "").split("\n")[0],
            "inbox item: %s" % (action.get("inbox") or "-")]


def _document(name: str, result: Dict[str, Any], **extra: Any) -> Dict[str, Any]:
    body = {"command": name, "result": "ok" if result.get("exitCode", 0) == 0 else "failed",
            "changed": result.get("changed", []), "comparison": result.get("comparison")}  # type: Dict[str, Any]
    body.update(extra)
    body["next"] = result.get("next")
    return jsonio.document("command-result", body)


# --- arch new -------------------------------------------------------------------------------------------------

def _new_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--topic", required=True, help="what the comparison decides")
    parser.add_argument("--areas", required=True, help="affected areas, comma-separated")
    parser.add_argument("--rules", default=None, help="rule IDs that must be in scope, comma-separated")
    parser.add_argument("--trigger", default=None, help="T1 to T5 (none when the user asked for the comparison)")
    parser.add_argument("--started-by", default="ai", choices=("ai", "user"),
                        help="who started the comparison (default ai)")
    parser.add_argument("--preference", default=None,
                        help="the user's stated preference (a technology or variant idea); with --started-by user "
                             "the decision gets Origin: user when the winner matches it")
    parser.add_argument("--supersedes", default=None,
                        help="layers/tech decisions the change may supersede (trigger T1), comma-separated")
    parser.add_argument("--force", action="store_true",
                        help="start even when a comparison of the same topic is less than 30 days old")


@command("arch new", help="start an architecture comparison: next A<nnnnn> folder with brief.md and state.json",
         configure=_new_args, changes=True)
def arch_new(ctx, args) -> Outcome:
    try:
        result = flow.new_comparison(ctx.blueprint, args.topic, flow._split(args.areas), flow._split(args.rules),
                                     args.trigger, args.started_by, args.preference, flow._split(args.supersedes),
                                     args.force)
    except ArchError as exc:
        raise _error(exc)
    models = result["models"]
    lines = ["%s comparison %s: %s" % ("resumed" if result["resumed"] else "started", result["comparison"],
                                       result["state"]["topic"]),
             "models: architect %s, judge %s (from %s)" % (models["architect"], models["judge"], models["source"])]
    lines += _next_text(result["next"])
    doc = _document("arch new", result, resumed=result["resumed"], step=result["state"]["step"],
                    models={"architect": models["architect"], "judge": models["judge"], "source": models["source"]})
    return Outcome(0, "\n".join(lines), doc, changed=result["changed"])


# --- arch metrics / score / record ----------------------------------------------------------------------------

def _id_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("id", help="comparison ID, e.g. A00001")


@command("arch metrics", help="validate the variants, run the knock-out check and write metrics.json",
         configure=_id_args, changes=True)
def arch_metrics(ctx, args) -> Outcome:
    try:
        result = flow.run_metrics(ctx.blueprint, args.id)
    except ArchError as exc:
        raise _error(exc)
    lines = ["%s: viable %s; excluded %s; step %s" % (
        args.id, ", ".join(result["viable"]) or "none",
        ", ".join("%s (%s)" % item for item in sorted(result["excluded"].items())) or "none", result["step"])]
    lines += ["warning: %s" % w for w in result["warnings"]]
    if result["exitCode"]:
        lines += ["problem: %s" % p for p in result["problems"]]
    lines += _next_text(result["next"])
    doc = _document("arch metrics", result, step=result["step"], viable=result["viable"],
                    excluded=result["excluded"], problems=result["problems"], warnings=result["warnings"])
    return Outcome(result["exitCode"], "\n".join(lines), doc, changed=result["changed"])


@command("arch score", help="validate the score files, compute weighted scores, agreement and tie-breaks",
         configure=_id_args, changes=True)
def arch_score(ctx, args) -> Outcome:
    try:
        result = flow.run_score(ctx.blueprint, args.id)
    except ArchError as exc:
        raise _error(exc)
    lines = []
    for number, problems in sorted(result.get("rejected", {}).items()):
        lines.append("rejected scores-%s.json (the judge is re-run once):" % number)
        lines += ["  %s" % p for p in problems]
    for number in result.get("missing", []):
        lines.append("missing scores-%d.json" % number)
    scoring = result.get("scoring") or {}
    for number, item in sorted((scoring.get("passes") or {}).items()):
        lines.append("pass %s: %s (winner %s)" % (number, ", ".join(
            "%s %.2f" % (v, s) for v, s in sorted(item["weighted"].items())), item["winner"]))
    if result.get("thirdPassNeeded"):
        lines.append("the passes disagree: a third pass is needed")
    elif scoring.get("winner"):
        lines.append("final: %s; winner %s; passes agreed: %s; tie-break: %s" % (
            ", ".join("%s %.2f" % (v, s) for v, s in sorted(scoring["final"].items())) or "-", scoring["winner"],
            "yes" if scoring.get("agreed") else ("not judged" if scoring.get("noAlternative") else "no"),
            (scoring.get("tieBreak") or {}).get("rule", "none")))
    lines += _next_text(result["next"])
    doc = _document("arch score", result, step=result["step"], thirdPassNeeded=result.get("thirdPassNeeded", False),
                    rejected=result.get("rejected", {}), missing=result.get("missing", []),
                    scoring=result.get("scoring"))
    return Outcome(result["exitCode"], "\n".join(lines), doc, changed=result["changed"])


@command("arch record", help="write result.md, the decision record (with supersede links) and the architecture event",
         configure=_id_args, changes=True)
def arch_record(ctx, args) -> Outcome:
    try:
        result = flow.run_record(ctx.blueprint, args.id)
    except ArchError as exc:
        raise _error(exc)
    record = result["record"]
    text = "%s recorded: winner %s, decision %s (%s, Origin: %s%s), event %s" % (
        args.id, record["winner"], record["decision"], record.get("decisionPath"), record.get("origin"),
        ", supersedes " + ", ".join(record["supersedes"]) if record.get("supersedes") else "", record.get("event"))
    doc = _document("arch record", result, step="done", record=record)
    return Outcome(0, text, doc, changed=result["changed"])


# --- arch status ----------------------------------------------------------------------------------------------

def _status_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("id", nargs="?", default=None, help="comparison ID (default: all)")


@command("arch status", help="print the state of one or all comparisons and the next action", configure=_status_args)
def arch_status(ctx, args) -> Outcome:
    try:
        info = flow.status(ctx.blueprint, args.id)
    except ArchError as exc:
        raise _error(exc)
    items = info["comparisons"]
    lines = [item["lines"] for item in items] or ["no comparisons"]
    if args.id and items:
        lines += _next_text(items[0]["next"])
    for item in items:
        item.pop("lines", None)
    doc = jsonio.document("arch-status", {"comparisons": items, "open": info["open"]})
    return Outcome(0, "\n".join(lines), doc)
