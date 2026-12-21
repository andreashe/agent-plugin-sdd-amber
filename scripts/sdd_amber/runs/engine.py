"""Steps and state transitions of a run (shared by rebuild and implement).

A step is a dict::

    {"n", "id", "label", "phase", "area", "agent", "modelKey", "instruction", "state", "attempts", "failures",
     "startedAt", "endedAt", "pausedSeconds", "durationSeconds", "lastFailure", "repair"}

* ``state``: pending | running | done | failed (an attempt failed, a retry follows) | blocked | skipped.
* ``attempts`` counts started attempts, ``failures`` failed gates; the attempt number shown is ``failures + 1``.
* Durations run from the first ``next`` of a step to the ``advance`` that passes it, minus the time the run spent
  paused or blocked meanwhile (``pausedSeconds``), in whole seconds.

``state["current"]`` is the index of the current step in ``state["steps"]``; it never points at a skipped step
while the run is not done. Rules of the run are ``state["rules"]``: ``{rule id: {"area": "area:x", "state"}}``.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sdd_amber.machine import jsonio
from sdd_amber.runs import clock, history
from sdd_amber.runs.phases import FINISHED_STEP_STATES

STOPPED_WITHOUT_PROGRESS = "stopped without progress"


def make_step(step_id: str, label: str, phase: str, area: Optional[str] = None, agent: Optional[str] = None,
              model_key: Optional[str] = None, instruction: Optional[str] = None, skipped: bool = False,
              repair: bool = False) -> Dict[str, Any]:
    return {"n": 0, "id": step_id, "label": label, "phase": phase,
            "area": {"ref": "area:" + area} if area else None, "agent": agent, "modelKey": model_key,
            "instruction": instruction, "state": "skipped" if skipped else "pending", "attempts": 0, "failures": 0,
            "startedAt": None, "endedAt": None, "pausedSeconds": 0, "durationSeconds": None, "lastFailure": None,
            "repair": repair}


def max_attempts(config: Dict[str, Any]) -> int:
    """``amber.json`` -> ``rebuild.maxAttempts`` (3 when missing or invalid); applies to rebuild and implement."""
    rebuild = config.get("rebuild") if isinstance(config.get("rebuild"), dict) else {}
    value = rebuild.get("maxAttempts")
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 1 else 3


def area_id(step: Optional[Dict[str, Any]]) -> Optional[str]:
    area = (step or {}).get("area")
    if isinstance(area, dict) and str(area.get("ref", "")).startswith("area:"):
        return area["ref"][5:]
    return None


def renumber(state: Dict[str, Any]) -> None:
    for index, step in enumerate(state["steps"], 1):
        step["n"] = index


def new_state(kind: str, schema_name: str, steps: List[Dict[str, Any]], rules: Dict[str, Dict[str, Any]],
              scope: List[Dict[str, Any]], max_attempts: int, run_id: str) -> Dict[str, Any]:
    now = clock.now_iso()
    state = jsonio.document(schema_name, {
        "kind": kind, "state": "running", "reason": None, "step": None, "area": None, "attempt": 0,
        "startedAt": now, "updatedAt": now, "scope": scope, "progress": {"done": 0, "total": 0, "areas": {}},
        "blocked": [], "assumptions": [],
        "runId": run_id, "endedAt": None, "maxAttempts": max_attempts, "current": 0, "steps": steps,
        "rules": rules, "pausedAt": None, "attemptsFailed": 0, "marker": None})  # type: Dict[str, Any]
    renumber(state)
    skip_to_active(state)
    refresh_summary(state)
    return state


# --- reading --------------------------------------------------------------------------------------------------

def current_step(state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    index = state.get("current")
    steps = state.get("steps") or []
    if isinstance(index, int) and 0 <= index < len(steps):
        return steps[index]
    return None


def step_by_id(state: Dict[str, Any], step_id: str, area: Optional[str] = None) -> Optional[Dict[str, Any]]:
    for step in state["steps"]:
        if step["id"] == step_id and (area is None or area_id(step) == area):
            return step
    return None


def ticked_rules(state: Dict[str, Any]) -> int:
    return sum(1 for item in (state.get("rules") or {}).values() if item.get("state") == "done")


def marker(state: Dict[str, Any]) -> Dict[str, Any]:
    """The Stop hook's progress marker (section 6.3): step number plus number of ticked rules."""
    step = current_step(state)
    return {"step": step["n"] if step else len(state.get("steps") or []), "ticked": ticked_rules(state),
            "failures": sum(int(s.get("failures") or 0) for s in state.get("steps") or [])}


def refresh_summary(state: Dict[str, Any]) -> None:
    """Recompute the fixed summary keys of section 8.6 from the steps and rules."""
    step = current_step(state)
    if state.get("state") == "done" or step is None:
        state["step"], state["area"], state["attempt"] = ("done" if state.get("state") == "done" else None), None, 0
    else:
        state["step"] = step["label"]
        state["area"] = step["area"]
        state["attempt"] = int(step.get("failures") or 0) + (1 if step["state"] in ("running", "failed") else 0)
    areas = {}  # type: Dict[str, Dict[str, int]]
    done = 0
    for rule_id, item in (state.get("rules") or {}).items():
        ref = str(item.get("area") or "")
        name = ref.split(":", 1)[1] if ":" in ref else ref
        bucket = areas.setdefault(name, {"done": 0, "total": 0})
        bucket["total"] += 1
        if item.get("state") == "done":
            bucket["done"] += 1
            done += 1
    state["progress"] = {"done": done, "total": len(state.get("rules") or {}), "areas": areas}
    state["marker"] = marker(state)


# --- moving -----------------------------------------------------------------------------------------------------

def skip_to_active(state: Dict[str, Any]) -> None:
    """Move ``current`` forward over finished (done, skipped, blocked) steps."""
    steps = state["steps"]
    index = state.get("current") or 0
    while index < len(steps) and steps[index]["state"] in FINISHED_STEP_STATES:
        index += 1
    state["current"] = index


def start_current(state: Dict[str, Any]) -> Dict[str, Any]:
    """Mark the current step running (``next``). Idempotent for a running step."""
    step = current_step(state)
    if step is None:
        raise ValueError("no current step")
    if step["state"] in ("pending", "failed"):
        if step["startedAt"] is None:
            step["startedAt"] = clock.now_iso()
        step["state"] = "running"
        step["attempts"] = int(step["failures"]) + 1
    return step


def _finish_times(step: Dict[str, Any]) -> None:
    step["endedAt"] = clock.now_iso()
    if step["startedAt"] is None:
        step["startedAt"] = step["endedAt"]
    total = clock.seconds_between(step["startedAt"], step["endedAt"])
    step["durationSeconds"] = max(0, total - int(step.get("pausedSeconds") or 0))


def pass_current(state: Dict[str, Any], root: Any = None, rules_count: int = 0) -> Dict[str, Any]:
    """The gate passed: the step is done; ``current`` moves on. A history line is appended when ``root`` is given."""
    step = current_step(state)
    if step is None:
        raise ValueError("no current step")
    if step["attempts"] == 0:
        step["attempts"] = int(step["failures"]) + 1
    step["state"] = "done"
    _finish_times(step)
    if root is not None:
        history.append(root, state["kind"], state.get("runId") or "", step["phase"], step["durationSeconds"],
                       rules_count)
    skip_to_active(state)
    return step


def fail_current(state: Dict[str, Any], failure: str, max_attempts: Optional[int] = None) -> str:
    """The gate failed: count the attempt. Returns ``"retry"`` or ``"blocked"`` (after ``max_attempts`` failures)."""
    step = current_step(state)
    if step is None:
        raise ValueError("no current step")
    limit = int(max_attempts or state.get("maxAttempts") or 3)
    step["failures"] = int(step["failures"]) + 1
    step["attempts"] = max(int(step["attempts"]), int(step["failures"]))
    step["lastFailure"] = failure
    state["attemptsFailed"] = int(state.get("attemptsFailed") or 0) + 1
    if step["failures"] >= limit:
        block_current(state, "%d failed attempts; last failure: %s" % (step["failures"], first_line(failure)))
        return "blocked"
    step["state"] = "failed"
    return "retry"


def block_current(state: Dict[str, Any], reason: str) -> Dict[str, Any]:
    """Mark the current step blocked (it counts as finished for ``percent.steps``) and record the reason."""
    step = current_step(state)
    if step is None:
        raise ValueError("no current step")
    step["state"] = "blocked"
    if step["lastFailure"] is None:
        step["lastFailure"] = reason
    step["endedAt"] = clock.now_iso()
    ref = step["area"]["ref"] if step.get("area") else "step:%s" % step["label"]
    state["blocked"] = [b for b in state.get("blocked") or [] if b.get("ref") != ref] + [
        {"ref": ref, "reason": "%s: %s" % (step["label"], first_line(reason))}]
    return step


def continue_after_block(state: Dict[str, Any]) -> None:
    """A blocked step that does not stop the run (code green): move on to the next step."""
    skip_to_active(state)


def stop_blocked(state: Dict[str, Any], reason: str) -> None:
    """The run stops with status ``blocked`` (the current step stays the blocked one)."""
    state["state"] = "blocked"
    state["reason"] = reason
    state["pausedAt"] = clock.now_iso()


def insert_before_current(state: Dict[str, Any], step: Dict[str, Any]) -> None:
    """Insert a step (a repair) before the current one and make it current; the total grows by one."""
    index = state["current"]
    state["steps"].insert(index, step)
    renumber(state)


def skip_step(step: Dict[str, Any]) -> None:
    if step["state"] in ("pending", "failed"):
        step["state"] = "skipped"


def unskip_step(step: Dict[str, Any]) -> None:
    if step["state"] == "skipped":
        step["state"] = "pending"


# --- pause, resume, end ------------------------------------------------------------------------------------------

def pause(state: Dict[str, Any], reason: str) -> bool:
    """``running`` -> ``paused``. Returns False when the run is not running."""
    if state.get("state") != "running":
        return False
    state["state"] = "paused"
    state["reason"] = reason
    state["pausedAt"] = clock.now_iso()
    return True


def _credit_pause(state: Dict[str, Any]) -> None:
    paused = clock.seconds_between(state.get("pausedAt"), clock.now_iso())
    step = current_step(state)
    if step is not None and step["state"] in ("running", "failed") and step["startedAt"]:
        step["pausedSeconds"] = int(step.get("pausedSeconds") or 0) + paused
    state["pausedAt"] = None


def resume(state: Dict[str, Any]) -> str:
    """``paused`` -> ``running``; ``blocked`` -> ``running`` with the blocked step's attempt counter reset.

    Returns what happened: ``resumed``, ``unblocked``, ``running`` (nothing to do) or the final state.
    """
    current = state.get("state")
    if current == "paused":
        _credit_pause(state)
        state["state"], state["reason"] = "running", None
        return "resumed"
    if current == "blocked":
        step = current_step(state)
        state["pausedAt"] = None
        if step is not None and step["state"] == "blocked":
            step.update({"state": "pending", "failures": 0, "attempts": 0, "startedAt": None, "endedAt": None,
                         "pausedSeconds": 0, "durationSeconds": None})
            ref = step["area"]["ref"] if step.get("area") else "step:%s" % step["label"]
            state["blocked"] = [b for b in state.get("blocked") or [] if b.get("ref") != ref]
        state["state"], state["reason"] = "running", None
        return "unblocked"
    return current or "running"


def finish(state: Dict[str, Any], final_state: str = "done", reason: Optional[str] = None) -> None:
    """End the run (``done`` or ``aborted``)."""
    if state.get("pausedAt"):
        _credit_pause(state)
    state["state"] = final_state
    state["reason"] = reason
    state["endedAt"] = clock.now_iso()
    if final_state == "done":
        state["current"] = len(state["steps"])


def first_line(text: Optional[str]) -> str:
    lines = [line.strip() for line in (text or "").split("\n") if line.strip()]
    return lines[0] if lines else ""
