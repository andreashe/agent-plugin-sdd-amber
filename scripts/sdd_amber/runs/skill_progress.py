"""``.amber/progress.json`` for skills that have no run state machine (``init``, ``resolve``, ``extract``, ...).

Other applications read one file to see what is going on, in every phase. ``implement`` and ``rebuild`` write the
file from their run state (:mod:`sdd_amber.runs.progress`); every other skill writes it through this module:

- ``preflight --skill <s>`` begins the skill's progress with its default steps (``DEFAULT_STEPS``),
- ``phase step <id>`` marks the step running (the step before it done),
- ``last-run --skill <s>`` ends it (``done``, or ``blocked``/``aborted`` for those results).

A skill started by another skill while that one's progress is open (``architect`` inside ``resolve``) does not replace
it; an open progress older than two hours counts as abandoned.

An open ``implement`` or ``rebuild`` run owns the file: while one is running, paused or blocked this module writes
nothing. The document has the same schema (``sdd-amber/progress``): ``run.kind`` is the skill, every step has the
phase ``skill`` and a ``label``.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from sdd_amber.machine import jsonio
from sdd_amber.machine.validator import validate_named
from sdd_amber.platform.fsio import atomic_write_text
from sdd_amber.runs import clock, live
from sdd_amber.runs.phases import PHASES

SKILL_PHASE = "skill"

# The steps each skill reports; the skill text names the same IDs in `sdd-amber phase step <id>`.
DEFAULT_STEPS = {
    "init": ["preflight", "create", "verify", "finish"],
    "presets": ["preflight", "plan", "install", "finish"],
    "extract": ["preflight", "history", "inventory", "extract", "finish"],
    "resolve": ["preflight", "take-requests", "apply", "ask", "archive", "finish"],
    "review": ["preflight", "checks", "review", "finish"],
    "release": ["preflight", "changelog", "write", "stamp", "finish"],
    "migrate": ["preflight", "plan", "apply", "finish"],
    "architect": ["preflight", "variants", "checks", "judge", "decision", "finish"],
    "rebuild-export": ["preflight", "export", "finish"],
    "rebuild-import": ["preflight", "check", "question", "import", "finish"],
}
SKILLS = tuple(DEFAULT_STEPS)
NESTED_SECONDS = 2 * 60 * 60
END_STATES = {"ok": "done", "partial": "done", "blocked": "blocked", "stopped": "aborted"}


def state_path(root: Path) -> Path:
    return Path(root) / ".amber" / ".state" / "skill-progress.json"


def _run_open(root: Path) -> bool:
    try:
        return any(data.get("state") in ("running", "paused", "blocked") for _, data in live.runs(root))
    except Exception:  # a broken run state must not stop a skill
        return False


def _load(root: Path) -> Optional[Dict[str, Any]]:
    try:
        data = json.loads(state_path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and data.get("skill") in SKILLS else None


def _step(step_id: str) -> Dict[str, Any]:
    return {"id": step_id, "state": "pending", "startedAt": None, "endedAt": None}


def _finish(step: Dict[str, Any], now: str, state: str = "done") -> None:
    if step["state"] == "running":
        step["state"] = state
        step["endedAt"] = now
    elif step["state"] == "pending" and state != "done":
        step["state"] = "skipped"


def _duration(step: Dict[str, Any]) -> Optional[int]:
    if step.get("startedAt") and step.get("endedAt"):
        return clock.seconds_between(step["startedAt"], step["endedAt"])
    return None


def build(data: Dict[str, Any]) -> Dict[str, Any]:
    """The ``progress`` document of a skill state."""
    steps = data["steps"]
    finished = sum(1 for s in steps if s["state"] in ("done", "skipped", "blocked"))
    current = next((s for s in steps if s["state"] == "running"), None)
    entries = []
    for n, step in enumerate(steps, 1):
        entries.append({"n": n, "phase": SKILL_PHASE, "label": step["id"], "area": None, "state": step["state"],
                        "attempts": 1 if step["startedAt"] else 0, "startedAt": step["startedAt"],
                        "endedAt": step["endedAt"], "durationSeconds": _duration(step)})
    ended = data["state"] in ("done", "blocked", "aborted")
    skill_phase = {"id": SKILL_PHASE, "state": "done" if data["state"] == "done" else (
        "blocked" if data["state"] == "blocked" else "running"), "startedAt": data["startedAt"],
        "endedAt": data.get("endedAt"), "durationSeconds": clock.seconds_between(
            data["startedAt"], data["endedAt"]) if ended and data.get("endedAt") else None}
    end = data.get("endedAt") or clock.now_iso()
    return jsonio.document("progress", {
        "run": {"id": data["id"], "kind": data["skill"], "scope": [], "state": data["state"],
                "reason": data.get("reason"), "startedAt": data["startedAt"], "updatedAt": data["updatedAt"],
                "endedAt": data.get("endedAt"), "elapsedSeconds": clock.seconds_between(data["startedAt"], end)},
        "current": None if current is None else {
            "phase": SKILL_PHASE, "label": current["id"], "area": None, "step": steps.index(current) + 1,
            "attempt": 1, "agent": None, "model": None, "startedAt": current["startedAt"]},
        "percent": {"steps": int(finished * 100 // len(steps)) if steps else 0, "rules": 0},
        "counts": {"steps": {"done": finished, "total": len(steps)}, "rules": {"done": 0, "total": 0, "blocked": 0},
                   "areas": {"done": 0, "total": 0, "blocked": 0}, "attemptsFailed": 0, "assumptions": 0},
        "phases": [{"id": phase, "state": "skipped"} for phase in PHASES] + [skill_phase],
        "steps": entries,
        "rules": [],
        "estimate": None,
    })


def _write(root: Path, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    data["updatedAt"] = clock.now_iso()
    document = build(data)
    errors = validate_named(document, "progress")
    if errors:
        raise ValueError("invalid progress document: " + "; ".join(errors[:5]))
    atomic_write_text(state_path(root), jsonio.dumps(data))
    atomic_write_text(Path(root) / ".amber" / "progress.json", jsonio.dumps(document))
    return document


def begin(root: Path, skill: str, steps: Optional[List[str]] = None, first: Optional[str] = None
          ) -> Optional[Dict[str, Any]]:
    """Start the progress of ``skill`` (replaces an older skill progress). ``None`` while a run owns the file."""
    if skill not in SKILLS or _run_open(root):
        return None
    open_one = _load(root)
    if (open_one is not None and open_one["state"] == "running" and open_one["skill"] != skill and
            clock.seconds_between(open_one["updatedAt"], clock.now_iso()) < NESTED_SECONDS):
        return None  # a skill started by another skill (architect inside resolve) keeps the outer progress
    now = clock.now_iso()
    ids = list(steps or DEFAULT_STEPS[skill])
    data = {"skill": skill, "id": "%s-%s" % (skill, now.replace(":", "").replace("-", "")[:15]), "state": "running",
            "reason": None, "startedAt": now, "updatedAt": now, "endedAt": None, "steps": [_step(i) for i in ids]}
    target = first or ids[0]
    return step(root, target, data=data)


def step(root: Path, step_id: str, data: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Mark ``step_id`` running; every earlier running step is done, earlier pending ones are skipped."""
    if _run_open(root):
        return None
    data = data or _load(root)
    if data is None or data["state"] != "running":
        return None
    ids = [s["id"] for s in data["steps"]]
    if step_id not in ids:
        data["steps"].insert(len(data["steps"]) - 1 if ids and ids[-1] == "finish" else len(data["steps"]),
                             _step(step_id))
        ids = [s["id"] for s in data["steps"]]
    now = clock.now_iso()
    index = ids.index(step_id)
    for earlier in data["steps"][:index]:
        _finish(earlier, now)
        if earlier["state"] == "pending":
            earlier["state"] = "skipped"
    target = data["steps"][index]
    if target["state"] != "running":
        target.update({"state": "running", "startedAt": now, "endedAt": None})
    return _write(root, data)


def end(root: Path, skill: str, result: str, reason: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """End the skill's progress (called by ``last-run``)."""
    if _run_open(root):
        return None
    data = _load(root)
    if data is None or data["skill"] != skill or data["state"] != "running":
        return None
    now = clock.now_iso()
    final = END_STATES.get(result, "done")
    for item in data["steps"]:
        if item["state"] == "running":
            item["state"] = "done" if final == "done" else ("blocked" if final == "blocked" else "skipped")
            item["endedAt"] = now
        elif item["state"] == "pending":
            item["state"] = "skipped"
    finish = data["steps"][-1] if data["steps"] else None
    if finish is not None and finish["id"] == "finish" and final == "done":
        finish.update({"state": "done", "startedAt": finish.get("startedAt") or now, "endedAt": now})
    data.update({"state": final, "endedAt": now, "reason": reason if final != "done" else None})
    return _write(root, data)
