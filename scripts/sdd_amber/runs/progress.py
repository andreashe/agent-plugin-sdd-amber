"""``.amber/progress.json`` (section 8.6.1): a view of a run state, written by :func:`write` at every state change.

The document validates against ``templates/schemas/progress.schema.json``. Phases: all 14 fixed IDs in the fixed
order, unused ones ``skipped``. Steps: every step of the run from the start (repairs add one each). Estimate: the
remaining steps times the median duration of finished steps of the same phase in this run, else from earlier runs
(``progress-history.jsonl``), else ``null``.
"""
from __future__ import annotations

from pathlib import Path
from statistics import median
from typing import Any, Dict, List, Optional

from sdd_amber.machine import jsonio
from sdd_amber.machine.validator import validate_named
from sdd_amber.platform.fsio import atomic_write_text
from sdd_amber.runs import clock, history
from sdd_amber.runs.phases import AREA_PHASES, FINISHED_STEP_STATES, PHASES, USED_BY

MAX_RULES_LISTED = 2000
STALE_SLACK_SECONDS = 15 * 60


def _percent(part: int, whole: int) -> int:
    if whole <= 0:
        return 0
    return max(0, min(100, int(part * 100 // whole)))


def _phase_state(steps: List[Dict[str, Any]]) -> str:
    states = [s["state"] for s in steps]
    if not states or all(s == "skipped" for s in states):
        return "skipped"
    if all(s in FINISHED_STEP_STATES for s in states):
        return "blocked" if "blocked" in states else "done"
    if any(s in ("running", "failed", "done", "blocked") for s in states):
        return "running"
    return "pending"


def _phases(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    used = USED_BY.get(state["kind"], PHASES)
    result = []
    for phase in PHASES:
        steps = [s for s in state["steps"] if s["phase"] == phase] if phase in used else []
        entry = {"id": phase, "state": _phase_state(steps)}  # type: Dict[str, Any]
        if entry["state"] != "skipped":
            starts = [s["startedAt"] for s in steps if s.get("startedAt")]
            entry["startedAt"] = min(starts, key=lambda t: clock.parse(t)) if starts else None
            finished = entry["state"] in ("done", "blocked")
            ends = [s["endedAt"] for s in steps if s.get("endedAt")]
            entry["endedAt"] = max(ends, key=lambda t: clock.parse(t)) if finished and ends else None
            entry["durationSeconds"] = sum(int(s.get("durationSeconds") or 0) for s in steps) if finished else None
        if phase in AREA_PHASES and entry["state"] != "skipped":
            areas = []
            for step in steps:
                if step.get("area"):
                    item = {"area": step["area"], "state": step["state"],
                            "durationSeconds": step.get("durationSeconds")}  # type: Dict[str, Any]
                    if step["state"] in ("running", "failed"):
                        item["attempt"] = int(step.get("failures") or 0) + 1
                    areas.append(item)
            entry["areas"] = areas
        result.append(entry)
    return result


def _step_entry(step: Dict[str, Any]) -> Dict[str, Any]:
    entry = {"n": step["n"], "phase": step["phase"], "area": step.get("area"), "state": step["state"],
             "attempts": int(step.get("attempts") or 0), "startedAt": step.get("startedAt"),
             "endedAt": step.get("endedAt"), "durationSeconds": step.get("durationSeconds")}  # type: Dict[str, Any]
    if step.get("lastFailure"):
        entry["lastFailure"] = step["lastFailure"]
    if step.get("repair"):
        entry["repair"] = True
    return entry


def estimate(state: Dict[str, Any], past: Optional[List[Dict[str, Any]]] = None) -> Optional[Dict[str, Any]]:
    """The estimate of the remaining time, or ``None`` without any basis (or when the run has ended)."""
    if state.get("state") in ("done", "aborted"):
        return None
    run_id = state.get("runId")
    past = [line for line in (past or []) if line.get("run") != run_id]
    remaining = [s for s in state["steps"] if s["state"] not in FINISHED_STEP_STATES]
    finished = [s for s in state["steps"] if s["state"] == "done" and isinstance(s.get("durationSeconds"), int)]
    by_phase_run = {}  # type: Dict[str, List[int]]
    for step in finished:
        by_phase_run.setdefault(step["phase"], []).append(step["durationSeconds"])
    by_phase_past = {}  # type: Dict[str, List[int]]
    for line in past:
        by_phase_past.setdefault(line["phase"], []).append(line["durationSeconds"])
    every = [d for values in by_phase_run.values() for d in values] or [
        d for values in by_phase_past.values() for d in values]
    if not every and remaining:
        return None
    total = 0.0
    relevant_run = relevant_past = 0
    runs_used = set()
    phases_seen = set()
    for step in remaining:
        phase = step["phase"]
        if phase in by_phase_run:
            total += median(by_phase_run[phase])
        elif phase in by_phase_past:
            total += median(by_phase_past[phase])
        else:
            total += median(every)
        if phase not in phases_seen:
            phases_seen.add(phase)
            relevant_run += len(by_phase_run.get(phase, []))
            relevant_past += len(by_phase_past.get(phase, []))
            runs_used.update(line.get("run") for line in past if line["phase"] == phase)
    count = relevant_run + relevant_past
    confidence = "low" if count < 3 else ("medium" if count < 10 else "high")
    seconds = int(round(total))
    from datetime import timedelta
    return {"remainingSeconds": seconds, "finishAt": clock.iso(clock.now() + timedelta(seconds=seconds)),
            "method": "median-step-duration",
            "basis": "%d finished steps of this run, %d earlier runs" % (len(finished), len(runs_used)),
            "confidence": confidence}


def elapsed_seconds(state: Dict[str, Any]) -> int:
    end = state.get("endedAt") or clock.now_iso()
    return clock.seconds_between(state.get("startedAt"), end)


def rule_entries(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [{"ref": "rule:" + rule_id, "area": item.get("area") or "", "state": item.get("state", "planned")}
            for rule_id, item in (state.get("rules") or {}).items()]


def build(state: Dict[str, Any], root: Optional[Path] = None, full_rules: bool = False) -> Dict[str, Any]:
    from sdd_amber.runs import engine
    steps = state["steps"]
    finished = sum(1 for s in steps if s["state"] in FINISHED_STEP_STATES)
    rules = rule_entries(state)
    done_rules = sum(1 for r in rules if r["state"] == "done")
    blocked_rules = sum(1 for r in rules if r["state"] == "blocked")
    area_steps = [s for s in steps if s.get("area")]
    area_names = []  # type: List[str]
    for step in area_steps:
        name = engine.area_id(step)
        if name and name not in area_names:
            area_names.append(name)
    areas_done = areas_blocked = 0
    for name in area_names:
        mine = [s for s in area_steps if engine.area_id(s) == name]
        if any(s["state"] == "blocked" for s in mine):
            areas_blocked += 1
        elif all(s["state"] in ("done", "skipped") for s in mine):
            areas_done += 1
    step = engine.current_step(state)
    current = None  # type: Optional[Dict[str, Any]]
    if step is not None and state.get("state") != "done":
        model_key = step.get("modelKey")
        models = state.get("models") or {}
        alias = models.get(model_key) if model_key else None
        current = {"phase": step["phase"], "area": step.get("area"), "step": step["n"],
                   "attempt": int(step.get("failures") or 0) + 1,
                   "agent": (step.get("agent") or "").split(":")[-1] or None,
                   "model": None if alias in (None, "inherit") else alias, "startedAt": step.get("startedAt")}
    document = jsonio.document("progress", {
        "run": {"id": state.get("runId") or "", "kind": state["kind"],
                "scope": [s for s in state.get("scope") or [] if isinstance(s, dict)],
                "state": state["state"], "reason": state.get("reason"), "startedAt": state["startedAt"],
                "updatedAt": state["updatedAt"], "endedAt": state.get("endedAt"),
                "elapsedSeconds": elapsed_seconds(state)},
        "current": current,
        "percent": {"steps": _percent(finished, len(steps)), "rules": _percent(done_rules, len(rules))},
        "counts": {"steps": {"done": finished, "total": len(steps)},
                   "rules": {"done": done_rules, "total": len(rules), "blocked": blocked_rules},
                   "areas": {"done": areas_done, "total": len(area_names), "blocked": areas_blocked},
                   "attemptsFailed": int(state.get("attemptsFailed") or 0),
                   "assumptions": len(state.get("assumptions") or [])},
        "phases": _phases(state),
        "steps": [_step_entry(s) for s in steps],
    })  # type: Dict[str, Any]
    if state.get("kind") == "implement" and isinstance(state.get("review"), dict):
        from sdd_amber.implement import review as review_mod
        document["counts"]["review"] = review_mod.counts(state["review"])
    if len(rules) > MAX_RULES_LISTED and not full_rules:
        document["rulesOmitted"] = True
    else:
        document["rules"] = rules
    document["estimate"] = estimate(state, history.read(root) if root is not None else [])
    return document


def stalled(state: Dict[str, Any]) -> bool:
    """Running, but the last update is older than the longest step duration plus 15 minutes."""
    if state.get("state") != "running":
        return False
    longest = max([int(s.get("durationSeconds") or 0) for s in state.get("steps") or []] + [0])
    age = clock.seconds_between(state.get("updatedAt"), clock.now_iso())
    return age > longest + STALE_SLACK_SECONDS


def write(root: Path, state: Dict[str, Any]) -> Dict[str, Any]:
    """Build, validate and write ``.amber/progress.json`` atomically. Returns the document."""
    document = build(state, root)
    errors = validate_named(document, "progress")
    if errors:
        raise ValueError("invalid progress document: " + "; ".join(errors[:5]))
    atomic_write_text(Path(root) / ".amber" / "progress.json", jsonio.dumps(document))
    return document
