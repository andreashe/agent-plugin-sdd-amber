"""Phase 5: the hard checks of a rebuild and ``inbox/rebuild-report-<date>.md`` (section 5.10.2, rebuild-30 .. -34).

The verifier agent writes ``.amber/rebuild-verdicts.json`` (schema ``sdd-amber/rebuild-verdicts``)::

    {"schema": "sdd-amber/rebuild-verdicts", "schemaVersion": 1,
     "items": [{"id": "fees-F1", "verdict": "pass", "reason": "one line", "evidence": "src/fees.py:12"}]}

It needs a verdict for every ``Verify: review`` rule of the build-order areas, every rule of the layers kept and
every fixed requirement. A missing file or missing verdicts make the gate fail *without* a repair step (the
verifier runs again). Otherwise the CLI runs all hard checks; the result is ``passed``, ``passed-with-unverified``
or ``failed`` and stands in the first line of the report. ``failed`` counts as a failed attempt and inserts a
repair step for the implementer.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.checks import apidiff, golden, progress as checklist
from sdd_amber.machine.validator import validate_named
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf
from sdd_amber.rebuild import hashes, testing
from sdd_amber.rebuild.gates import Context, Gate, _rule_state, _tick, fail, ok
from sdd_amber.runs import clock

PASS, FAIL, UNVERIFIED = "pass", "fail", "unverified"
VERDICTS = ".amber/rebuild-verdicts.json"


def verdicts_path(root: Path) -> Path:
    return Path(root) / VERDICTS


def read_verdicts(root: Path) -> Tuple[Optional[Dict[str, Dict[str, Any]]], List[str]]:
    """``({id: item}, problems)``; ``(None, problems)`` when the file is missing or invalid."""
    path = verdicts_path(root)
    if not path.is_file():
        return None, ["%s is missing (the verifier writes it)" % VERDICTS]
    try:
        data = json.loads(read_text_lf(path))
    except ValueError as exc:
        return None, ["%s is not valid JSON: %s" % (VERDICTS, exc)]
    errors = validate_named(data, "rebuild-verdicts")
    if errors:
        return None, ["%s: %s" % (VERDICTS, e) for e in errors[:10]]
    return {item["id"]: item for item in data["items"]}, []


def required_verdicts(bp: Blueprint, state: Dict[str, Any], build_order: List[str]) -> List[str]:
    """Review items of the checklist plus every fixed requirement of the build-order areas."""
    items = [i.id for i in checklist.read_items(bp.root) if i.kind == "review"]
    for area in build_order:
        spec = bp.specs.get(area)
        if spec is None:
            continue
        for entry in spec.fixed:
            if entry.status != "removed" and not entry.struck and entry.id not in items:
                items.append(entry.id)
    return items


class Collector:
    def __init__(self) -> None:
        self.items = []  # type: List[Dict[str, str]]

    def add(self, item_id: str, check: str, state: str, detail: str = "") -> None:
        self.items.append({"id": item_id, "check": check, "state": state, "detail": " ".join(detail.split())})

    def result(self) -> str:
        states = {item["state"] for item in self.items}
        if FAIL in states:
            return "failed"
        if UNVERIFIED in states:
            return "passed-with-unverified"
        return "passed"


def _source_inbox(config: Dict[str, Any]) -> List[str]:
    source = Path(config["options"]["source"])
    if not (source / ".amber").is_dir():
        return ["(the source project %s is not reachable)" % source]
    bp = Blueprint(source)
    lines = [bp.rel(p) for p in bp.inbox_files()]
    summary = bp.inbox_summary()
    if summary["questionsUnanswered"]:
        lines.append("%d unanswered question(s) in inbox/questions.md" % summary["questionsUnanswered"])
    return lines


def checks(ctx: Context, verdicts: Dict[str, Dict[str, Any]]) -> Tuple[Collector, List[str]]:
    bp = ctx.bp
    out = Collector()
    changed = []  # type: List[str]
    run = testing.execute(bp)
    problem = testing.problem(run)
    if problem:
        out.add("tests", "tests", FAIL, problem)
    else:
        changed += _tick(ctx, run)
        bp = ctx.bp
        for item in checklist.verify(bp).items:
            out.add(item["id"], "tests", item["state"], item["detail"])
    fingerprints = hashes.verify(bp, ctx.state)
    if fingerprints.reason:
        out.add("fingerprints", "fingerprint", UNVERIFIED, fingerprints.reason)
    for item in fingerprints.items:
        check = "fingerprint" if item.get("area") or item.get("kind") == "added" else "protected"
        out.add(item["id"], check, item["state"], item["detail"])
    api = apidiff.run(bp)
    if api.extra.get("applicable", True) or api.result != "pass":
        out.add("api-diff", "contract", api.result, api.reason or "; ".join(
            "%s %s" % (i["id"], i["detail"]) for i in api.items if i["state"] != PASS))
        if api.result == PASS:
            ids = [i.id for i in checklist.read_items(bp.root) if i.kind == "contract"]
            if ids:
                checklist.tick(bp, ids=ids)
    gold = golden.run(bp)
    for item in gold.items:
        out.add(item["id"], "golden", item["state"], item["detail"])
    passing = [item["id"] for item in gold.items if item["state"] == PASS]
    known = {i.id for i in checklist.read_items(bp.root)}
    if [i for i in passing if i in known]:
        checklist.tick(bp, ids=[i for i in passing if i in known])
    entries = bp.entry_map()
    fixed_ids = [i for i in required_verdicts(bp, ctx.state, ctx.config["buildOrder"])
                 if i in entries and entries[i].fixed]
    for rule_id in fixed_ids:
        verdict = verdicts.get(rule_id, {})
        if entries[rule_id].verify == "test" and run.outcome(rule_id).state == "pass":
            out.add(rule_id, "fixed", PASS, "passing test")
        elif verdict.get("verdict") == PASS:
            out.add(rule_id, "fixed", PASS, verdict.get("reason", ""))
        else:
            out.add(rule_id, "fixed", verdict.get("verdict", FAIL) if verdict else FAIL,
                    verdict.get("reason", "no passing test and no pass verdict"))
    review_ids = [i.id for i in checklist.read_items(bp.root) if i.kind == "review"]
    ticks = []
    for rule_id in review_ids:
        verdict = verdicts.get(rule_id, {})
        state = verdict.get("verdict", UNVERIFIED)
        out.add(rule_id, "review", state, "%s%s" % (verdict.get("reason", ""), (
            " (" + verdict["evidence"] + ")") if verdict.get("evidence") else ""))
        if state == PASS:
            ticks.append(rule_id)
    if ticks:
        checklist.tick(bp, ids=ticks)
        _rule_state(ctx, ticks, "done")
        from sdd_amber.rebuild import restore as restore_mod
        changed += restore_mod.restore(bp, ctx.state, ticks)
        ctx.fresh()
    for path in sorted(ctx.bp.inbox_dir.glob("rebuild-test-doubt-*.md")) if ctx.bp.inbox_dir.is_dir() else []:
        out.add(ctx.bp.rel(path), "test-doubt", UNVERIFIED, "open test doubt: decide with /sdd-amber:resolve")
    for item in ctx.state.get("blocked") or []:
        out.add(item["ref"], "blocked", FAIL, item["reason"])
    return out, changed


def report_text(ctx: Context, out: Collector, source_items: Optional[List[str]]) -> str:
    result = out.result()
    options = ctx.config["options"]
    lines = ["Result: %s" % result, "", "# Rebuild report %s" % clock.today(), "",
             "- Source: %s (version %s)" % (options["source"], ctx.config.get("sourceVersion") or "?"),
             "- Run: %s" % ctx.state.get("runId"), "- Attempt: %d" % (int(ctx.step.get("failures") or 0) + 1), ""]
    for title, state in (("Failed", FAIL), ("Unverified (a human must sign these off)", UNVERIFIED)):
        chosen = [i for i in out.items if i["state"] == state]
        lines.append("## %s (%d)" % (title, len(chosen)))
        lines += ["- `%s` (%s): %s" % (i["id"], i["check"], i["detail"] or state) for i in chosen] or ["None."]
        lines.append("")
    counts = {}  # type: Dict[str, int]
    for item in out.items:
        if item["state"] == PASS:
            counts[item["check"]] = counts.get(item["check"], 0) + 1
    lines.append("## Passed")
    lines += ["- %s: %d" % (check, n) for check, n in sorted(counts.items())] or ["None."]
    lines.append("")
    if source_items is not None:
        lines.append("## Open inbox items of the source (inbox-override: yes)")
        lines += ["- %s" % item for item in source_items] or ["None."]
        lines.append("")
    return "\n".join(lines)


def gate(ctx: Context) -> Gate:
    bp = ctx.fresh()
    verdicts, problems = read_verdicts(bp.root)
    if verdicts is not None:
        missing = [i for i in required_verdicts(bp, ctx.state, ctx.config["buildOrder"]) if i not in verdicts]
        if missing:
            problems = ["%s has no verdict for: %s" % (VERDICTS, ", ".join(missing))]
    if problems:
        return fail("The verification cannot run yet:", *["- " + p for p in problems])
    out, changed = checks(ctx, verdicts or {})
    source_items = _source_inbox(ctx.config) if ctx.config["options"]["inboxOverride"] else None
    result = out.result()
    path = ctx.bp.inbox_dir / ("rebuild-report-%s.md" % clock.today())
    atomic_write_text(path, report_text(ctx, out, source_items))
    rel = ctx.bp.rel(path)
    ctx.state["result"] = result
    ctx.state["report"] = rel
    changed = [rel] + changed
    data = {"result": result, "report": rel,
            "failed": [i for i in out.items if i["state"] == FAIL][:50],
            "unverified": [i["id"] for i in out.items if i["state"] == UNVERIFIED][:200]}
    if result == "failed":
        lines = ["Verification result: failed (report %s). Repair these items:" % rel]
        lines += ["- %s (%s): %s" % (i["id"], i["check"], i["detail"]) for i in data["failed"]]
        return fail(*lines, repair=True, changed=changed, data=data)
    return ok(changed=changed, data=data)
