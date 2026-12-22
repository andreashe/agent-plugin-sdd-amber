"""Run state files (section 8.6): paths, loading, saving.

* rebuild: ``.amber/rebuild-state.json`` (committed, so a run can continue in another clone)
* implement: ``.amber/.state/implement-state.json`` (local)

The fixed keys of section 8.6 come first; the engine keeps its working data in further keys (``runId``, ``steps``,
``current``, ``rules``, ...), which the schemas allow. :func:`save` validates the document against
``<kind>-state.schema.json``, writes it atomically and then writes ``.amber/progress.json`` (every state change
of a run updates the progress file, section 8.6.1).

A *seed* is a state file without ``state`` key: ``rebuild scaffold`` writes one holding only ``originalStatus``
(D-record of B08); it is not a run yet, and :func:`load` returns ``None`` for it.
"""
from __future__ import annotations

from sdd_amber.platform import locking

import json
from pathlib import Path
from typing import Any, Dict, Optional

from sdd_amber.machine import jsonio
from sdd_amber.machine.validator import validate_named
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf
from sdd_amber.runs import clock

KINDS = ("rebuild", "implement")
FIXED_KEYS = ("schema", "schemaVersion", "kind", "state", "reason", "step", "area", "attempt", "startedAt",
              "updatedAt", "scope", "progress", "blocked", "assumptions")


class RunError(Exception):
    """A run request the CLI refuses. ``exit_code`` 1 = refused after checking, 2 = could not run."""

    def __init__(self, code: str, message: str, ref: Optional[str] = None, exit_code: int = 2) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.ref = ref
        self.exit_code = exit_code


def state_path(root: Path, kind: str) -> Path:
    if kind == "rebuild":
        return Path(root) / ".amber" / "rebuild-state.json"
    if kind == "implement":
        return Path(root) / ".amber" / ".state" / "implement-state.json"
    raise ValueError("unknown run kind %r" % kind)


def progress_path(root: Path) -> Path:
    return Path(root) / ".amber" / "progress.json"


def read_raw(root: Path, kind: str) -> Optional[Dict[str, Any]]:
    """The state file as a dict (seeds included); ``None`` when missing or unreadable."""
    path = state_path(root, kind)
    if not path.is_file():
        return None
    try:
        data = json.loads(read_text_lf(path))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def is_run(data: Optional[Dict[str, Any]]) -> bool:
    """A state file with a run status (a seed has none)."""
    return isinstance(data, dict) and data.get("state") in ("running", "paused", "blocked", "done", "aborted")


def load(root: Path, kind: str) -> Optional[Dict[str, Any]]:
    """The run state the engine can work with, or ``None`` when there is no run (no file, or a seed)."""
    data = read_raw(root, kind)
    return data if is_run(data) and isinstance(data.get("steps"), list) else None


def load_view(root: Path, kind: str) -> Optional[Dict[str, Any]]:
    """Like :func:`load`, but also accepts a state without the engine's working keys (read-only views)."""
    data = read_raw(root, kind)
    return data if is_run(data) else None


def new_run_id(kind: str) -> str:
    return "%s-%s" % (kind, clock.now().strftime("%Y-%m-%dT%H-%M-%S"))


def _save_unlocked(root: Path, state: Dict[str, Any], write_progress: bool = True) -> str:
    """Validate and write the state, then the progress file. Returns the state path relative to the root."""
    from sdd_amber.runs import engine, progress
    state["updatedAt"] = clock.now_iso()
    engine.refresh_summary(state)
    kind = state["kind"]
    document = jsonio.order_keys(state, FIXED_KEYS)
    errors = validate_named(document, "%s-state" % kind)
    if errors:
        raise ValueError("invalid %s state: %s" % (kind, "; ".join(errors[:5])))
    path = state_path(root, kind)
    atomic_write_text(path, jsonio.dumps(document))
    if write_progress:
        progress.write(root, state)
    return ".amber/rebuild-state.json" if kind == "rebuild" else ".amber/.state/implement-state.json"


def save(root: Path, state: Dict[str, Any], write_progress: bool = True) -> str:
    """Validate and write the state, then the progress file, under the blueprint write lock (D00119)."""
    with locking.hold(root):
        return _save_unlocked(root, state, write_progress)
