"""``implement start | next | advance | status | pause | resume | abort`` (section 8.4)."""
from __future__ import annotations

from typing import Any, Dict

from sdd_amber.cli.registry import EXIT_FAIL, CommandError, Outcome, command
from sdd_amber.implement import flow
from sdd_amber.runs import output as run_output
from sdd_amber.runs.state import RunError


def _call(function: Any, *args: Any, **kwargs: Any) -> Dict[str, Any]:
    try:
        return function(*args, **kwargs)
    except RunError as exc:
        raise CommandError(exc.code, exc.message, exc.ref, exc.exit_code)


def _text(doc: Dict[str, Any]) -> str:
    text = run_output.step_text(doc) if doc.get("status") else doc["reason"]
    summary = doc.get("summary")
    if summary and "implemented" in summary:
        text += "\nimplemented: %s" % (", ".join(summary["implemented"]) or "none")
        if summary["blocked"]:
            text += "\nblocked: %s" % "; ".join("%s (%s)" % (b["ref"], b["reason"]) for b in summary["blocked"])
        text += "\nassumptions: %s" % (", ".join(summary["assumptions"]) or "none")
        if summary["features"]:
            text += "\nfeatures: %s" % ", ".join("%s %s -> %s" % (f["id"], f["from"], f["to"])
                                                 for f in summary["features"])
    elif summary and "areas" in summary:
        text += "\nareas: %s\nrules: %s" % (", ".join(summary["areas"]), ", ".join(summary["rules"]))
        if summary["skipped"]:
            text += "\nleft out: %s" % "; ".join("%s (%s)" % (s["rule"], s["reason"]) for s in summary["skipped"])
    return text


def _configure_start(parser: Any) -> None:
    parser.add_argument("rules", nargs="*", metavar="rule-id", help="build exactly these planned rules")
    parser.add_argument("--area", default=None, help="only the rules of this area")
    parser.add_argument("--feature", default=None, metavar="E-id", help="only the rules of this feature event")


@command("implement start", help="check the preconditions and start an implement run (resumes a paused one)",
         configure=_configure_start, changes=True)
def implement_start(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.start, ctx.blueprint, args.area, args.feature, args.rules)
    return Outcome(0, _text(doc), doc, doc["changed"])


@command("implement next", help="print the current implement step and start it", changes=True)
def implement_next(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.next_step, ctx.blueprint)
    gate = doc.get("gate")
    return Outcome(0, _text(doc), doc, doc["changed"], result="ok" if gate is None or gate["passed"] else "fail")


@command("implement advance", help="run the gate of the current implement step", changes=True)
def implement_advance(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.advance, ctx.blueprint)
    gate = doc.get("gate")
    code = 0 if gate is None or gate["passed"] else EXIT_FAIL
    return Outcome(code, _text(doc), doc, doc["changed"], result="ok" if code == 0 else "fail")


def _configure_status(parser: Any) -> None:
    parser.add_argument("--rules", action="store_true", help="always include the complete rule list")


@command("implement status", help="print the implement run and its progress", configure=_configure_status)
def implement_status(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.status, ctx.blueprint, args.rules)
    return Outcome(0, run_output.status_text("implement", doc), doc)


@command("implement pause", help="pause the running implement run", changes=True)
def implement_pause(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.pause, ctx.blueprint)
    return Outcome(0, _text(doc), doc, doc["changed"])


@command("implement resume", help="resume a paused or blocked implement run", changes=True)
def implement_resume(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.resume, ctx.blueprint)
    return Outcome(0, _text(doc), doc, doc["changed"])


@command("implement abort", help="end the implement run, remove its test lock entries, keep all rules as they are",
         changes=True)
def implement_abort(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.abort, ctx.blueprint)
    return Outcome(0, _text(doc), doc, doc["changed"])
