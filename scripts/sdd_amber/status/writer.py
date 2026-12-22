"""Writing ``.amber/status.json`` atomically."""
from __future__ import annotations

from sdd_amber.platform import locking

from pathlib import Path

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import jsonio
from sdd_amber.platform.fsio import atomic_write_text
from sdd_amber.status.collect import collect
from sdd_amber.status.document import build_document


def status_path(root: Path) -> Path:
    return Path(root) / ".amber" / "status.json"


def _write_status_json_unlocked(root: Path) -> Path:
    """Compute the project status and write ``.amber/status.json``. Changes no other file."""
    document = build_document(collect(Blueprint(root), with_git=False))
    path = status_path(root)
    atomic_write_text(path, jsonio.dumps(document))
    return path


def write_status_json(root: Path) -> Path:
    """Compute and write ``.amber/status.json`` under the blueprint write lock (D00119)."""
    with locking.hold(root):
        return _write_status_json_unlocked(root)
