"""Automatic migration at the start of a session or a skill (migrate-10 .. migrate-12, D00123).

Runs only when it can succeed: a dry run comes first, and when that is not a clean plan nothing is written. A rulebook
with a *higher* version than the shipped one was written by a newer plugin (a team mate's) and is left alone.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from sdd_amber.blueprint import config as cfg, rulebook
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.migrate import run as run_mod
from sdd_amber.platform import locking


def _rulebook_outdated(root: Path) -> bool:
    state = run_mod.readme_state(root)
    if state["state"] != "outdated":
        return False
    return _version(state["shipped"]) >= _version(state["current"])


def _version(block: str) -> int:
    match = rulebook.MANAGED_START_RE.search(block)
    return int(match.group(1)) if match else 0


def _needed(root: Path) -> bool:
    bp = Blueprint(root)
    if bp.config_error is not None:
        return False
    state = cfg.format_check(bp.config)
    if state == "too-new" or not (state == "needs-migrate" or _rulebook_outdated(root)):
        return False
    try:
        return run_mod.run(bp, dry_run=True)["result"] == "planned"
    except run_mod.MigrateError:
        return False


def migrate_if_needed(root: Path, timeout: Optional[float] = None) -> Optional[Dict[str, Any]]:
    """Migrate when the plugin is newer than the blueprint. Returns ``{from, to, rulebook, backup, noteFile, changed}``
    or ``None`` when nothing was done."""
    if not _needed(root):
        return None
    try:
        with locking.hold(root, timeout):
            if not _needed(root):  # another session was faster
                return None
            result = run_mod.run(Blueprint(root))
    except (locking.LockTimeout, run_mod.MigrateError):
        return None
    return {"from": result["from"], "to": result["to"], "rulebook": result["readme"] == "outdated",
            "backup": result["backup"], "noteFile": result["noteFile"], "changed": result["changed"]}
