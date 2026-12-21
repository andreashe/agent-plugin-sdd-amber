"""``lock-tests on|off``: the manual test protection file ``.amber/.lock-tests`` (section 6.5)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from sdd_amber.checks.fingerprint import lock_path
from sdd_amber.platform.fsio import atomic_write_text

RUNNING_STATES = ("running", "paused", "blocked")


class LockError(Exception):
    def __init__(self, code: str, message: str) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message


def rebuild_in_progress(root: Path) -> Optional[str]:
    """The state (running, paused or blocked) of an unfinished rebuild, else ``None``."""
    path = Path(root) / ".amber" / "rebuild-state.json"
    if not path.is_file():
        return None
    try:
        with open(str(path), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return "running"   # unreadable state file: be careful and treat the rebuild as unfinished
    if isinstance(data, dict) and "state" not in data:
        return None        # a seed written by `rebuild scaffold`: the rebuild has not started yet
    state = data.get("state") if isinstance(data, dict) else None
    return state if state in RUNNING_STATES else (None if state in ("done", "aborted") else "running")


def lock_on(root: Path) -> Dict[str, Any]:
    """Create the empty lock file (an empty file locks everything under ``testPaths``)."""
    path = lock_path(root)
    if path.is_file():
        return {"state": "on", "created": False}
    atomic_write_text(path, "")
    return {"state": "on", "created": True}


def lock_off(root: Path) -> Dict[str, Any]:
    """Remove the lock file; refused while a rebuild is in progress."""
    state = rebuild_in_progress(root)
    if state:
        raise LockError("rebuild-running", "a rebuild is in progress (%s); the test lock is managed by the rebuild "
                        "and cannot be removed by hand" % state)
    path = lock_path(root)
    if not path.is_file():
        return {"state": "off", "removed": False}
    path.unlink()
    return {"state": "off", "removed": True}
