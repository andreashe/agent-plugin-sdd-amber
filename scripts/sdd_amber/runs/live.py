"""Read-only views of runs for other parts of the program, and the Stop hook's pause.

For ``status`` (``status.json`` runs[]): :func:`run_summaries`.
For the SessionStart hook (B10): :func:`session_parts` (e.g. ``rebuild in progress: 3 green (fees)``,
``implement 55% (green, fees)``, ``implement paused: run /sdd-amber:implement to resume``).
For the Stop hook (B10): :func:`running_run` / :func:`progress_marker` (step number plus ticked rules, also stored
in the state file as ``marker``) and :func:`pause_without_progress`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber.runs import engine, progress, state as run_state
from sdd_amber.runs.state import KINDS


def runs(root: Path, strict: bool = False) -> List[Tuple[str, Dict[str, Any]]]:
    """``[(kind, state)]`` of every run that exists (seeds excluded), rebuild first."""
    found = []
    for kind in KINDS:
        data = run_state.load(root, kind) if strict else run_state.load_view(root, kind)
        if data is not None:
            found.append((kind, data))
    return found


def running_run(root: Path, strict: bool = False) -> Optional[Tuple[str, Dict[str, Any]]]:
    """The run with status ``running``, if any."""
    for kind, data in runs(root, strict):
        if data.get("state") == "running":
            return kind, data
    return None


def progress_marker(root: Path) -> Optional[Dict[str, Any]]:
    """``{"kind", "step", "label", "ticked"}`` of the running run, else ``None`` (for the Stop hook)."""
    found = running_run(root)
    if found is None:
        return None
    kind, data = found
    mark = engine.marker(data)
    step = engine.current_step(data)
    return {"kind": kind, "step": mark["step"], "ticked": mark["ticked"], "failures": mark["failures"],
            "label": step["label"] if step else "done",
            # the step was handed out with `next` and the run is not stalled: an agent (maybe in the background)
            # is working on it (hooks-68)
            "working": bool(step and step.get("state") == "running" and not progress.stalled(data))}


def guard_info(root: Path) -> Optional[Dict[str, Any]]:
    """What the guard (policy D, B11) needs about a run with status ``running``: ``kind``, ``skeletonDone``
    (rebuild: amber.json and protectedPaths are protected from then on), ``source`` and ``oldCode`` (rebuild).
    ``None`` when no run is running (the seed of an import is never running)."""
    found = running_run(root)
    if found is None:
        return None
    kind, data = found
    skeleton = engine.step_by_id(data, "skeleton") if kind == "rebuild" else None
    options = data.get("options") or {}
    return {"kind": kind, "skeletonDone": bool(skeleton and skeleton.get("state") == "done"),
            "source": options.get("source"), "oldCode": options.get("oldCode")}


def pause_without_progress(root: Path) -> Optional[str]:
    """Pause the running run with the reason "stopped without progress" (Stop hook, section 6.3).

    Writes the state file and ``progress.json``. Returns the kind of the paused run, or ``None`` when no run was
    running.
    """
    found = running_run(root, strict=True)
    if found is None:
        return None
    kind, data = found
    if engine.pause(data, engine.STOPPED_WITHOUT_PROGRESS):
        run_state.save(root, data)
        return kind
    return None


def summary(kind: str, data: Dict[str, Any]) -> Dict[str, Any]:
    area = data.get("area")
    if isinstance(area, dict):
        area = area.get("ref")
    counts = data.get("progress") if isinstance(data.get("progress"), dict) else {}
    result = {"kind": kind, "state": data["state"],
              "step": data.get("step") if isinstance(data.get("step"), str) else None,
              "area": area if isinstance(area, str) else None,
              "progress": {"done": int(counts.get("done") or 0), "total": int(counts.get("total") or 0)},
              "reason": data.get("reason") if isinstance(data.get("reason"), str) else None,
              "details": "file:.amber/progress.json"}  # type: Dict[str, Any]
    if kind == "implement" and isinstance(data.get("review"), dict):
        from sdd_amber.implement import review as review_mod
        result["review"] = review_mod.counts(data["review"])  # loop round and open points (D00116)
    return result


def run_summaries(root: Path) -> List[Dict[str, Any]]:
    """The ``runs`` entries of ``status.json``."""
    return [summary(kind, data) for kind, data in runs(root)]


def assumption_count(root: Path) -> int:
    return sum(len(data.get("assumptions") or []) for _, data in runs(root))


def step_percent(data: Dict[str, Any]) -> int:
    steps = data.get("steps") or []
    finished = sum(1 for s in steps if s.get("state") in ("done", "skipped", "blocked"))
    return int(finished * 100 // len(steps)) if steps else 0


def session_text(kind: str, data: Dict[str, Any]) -> Optional[str]:
    """One part of the SessionStart line for a run, or ``None`` for a finished run."""
    state = data.get("state")
    step = engine.current_step(data)
    area = engine.area_id(step)
    if step is None and isinstance(data.get("area"), dict):
        area = engine.area_id({"area": data["area"]})
    label = step["label"] if step else (data.get("step") if isinstance(data.get("step"), str) else "?")
    if state == "running":
        if kind == "rebuild":
            return "rebuild in progress: %s%s" % (label, " (%s)" % area if area else "")
        return "%s %d%% (%s%s)" % (kind, step_percent(data), step["phase"] if step else label,
                                   ", " + area if area else "")
    if state == "paused":
        return "%s paused: run /sdd-amber:%s to resume" % (kind, kind)
    if state == "blocked":
        return "%s blocked at %s: fix the cause, then run /sdd-amber:%s" % (kind, label, kind)
    return None


def session_parts(root: Path) -> List[str]:
    return [text for text in (session_text(kind, data) for kind, data in runs(root)) if text]


def status_document(root: Path, kind: str, full_rules: bool = False) -> Optional[Dict[str, Any]]:
    """The live progress document of a run plus ``stalled`` (``rebuild status --json``, ``implement status``)."""
    data = run_state.load(root, kind)
    if data is None:
        return None
    document = progress.build(data, root, full_rules=full_rules)
    document["stalled"] = progress.stalled(data)
    return document
