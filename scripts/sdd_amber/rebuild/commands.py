"""``rebuild next | advance | status | pause | resume | clean`` (section 8.4). ``rebuild config`` and
``rebuild scaffold`` live in :mod:`sdd_amber.rebuild_config.commands`."""
from __future__ import annotations

from typing import Any, Dict

from sdd_amber.arch.flow import TRIGGERS
from sdd_amber.cli.registry import EXIT_FAIL, CommandError, Outcome, command
from sdd_amber.rebuild import flow
from sdd_amber.runs import output as run_output
from sdd_amber.runs.state import RunError


def _call(function: Any, *args: Any, **kwargs: Any) -> Dict[str, Any]:
    try:
        return function(*args, **kwargs)
    except RunError as exc:
        raise CommandError(exc.code, exc.message, exc.ref, exc.exit_code)


step_text = run_output.step_text


@command("rebuild next", help="print the current rebuild step (creates the run on the first call)", changes=True)
def rebuild_next(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.next_step, ctx.blueprint)
    return Outcome(0, step_text(doc), doc, doc["changed"])


def _configure_advance(parser: Any) -> None:
    parser.add_argument("--trigger", choices=TRIGGERS, default=None,
                        help="setup step only: a kept technology layer needs a comparison for this trigger")


@command("rebuild advance", help="run the gate of the current rebuild step", configure=_configure_advance,
         changes=True)
def rebuild_advance(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.advance, ctx.blueprint, args.trigger)
    gate = doc.get("gate")
    code = 0 if gate is None or gate["passed"] else EXIT_FAIL
    return Outcome(code, step_text(doc), doc, doc["changed"], result="ok" if code == 0 else "fail")


def _configure_status(parser: Any) -> None:
    parser.add_argument("--rules", action="store_true", help="always include the complete rule list")


@command("rebuild status", help="print the rebuild state and its progress", configure=_configure_status)
def rebuild_status(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.status, ctx.blueprint, args.rules)
    return Outcome(0, run_output.status_text("rebuild", doc), doc)


@command("rebuild pause", help="pause the running rebuild", changes=True)
def rebuild_pause(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.pause, ctx.blueprint)
    return Outcome(0, step_text(doc), doc, doc["changed"])


@command("rebuild resume", help="resume a paused or blocked rebuild (the blocked step starts again)", changes=True)
def rebuild_resume(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.resume, ctx.blueprint)
    if doc.get("status") is None:
        return Outcome(0, doc["reason"], doc)
    return Outcome(0, step_text(doc), doc, doc["changed"])


@command("rebuild clean", help="archive the runtime files of a finished rebuild", changes=True)
def rebuild_clean(ctx: Any, args: Any) -> Outcome:
    doc = _call(flow.clean, ctx.blueprint)
    return Outcome(0, "archived the rebuild runtime files", doc, doc["changed"])
