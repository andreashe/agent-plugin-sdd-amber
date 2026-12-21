"""This run's part of ``.amber/.lock-tests`` and the hashes of the test files it locked (implement-8, -9, -14).

``.lock-tests`` is shared with a rebuild and with the user. An implement run adds the test files that passed the red
gate and remembers exactly the lines it added (``state["lock"]["added"]``); ``done`` and ``abort`` remove those and
nothing else. An existing but empty file already locks everything under ``testPaths``: nothing is added then. A
file the run created is deleted again when no line is left. The hashes (``state["locked"]``: area -> file -> hash)
belong to the run too, so the shared fingerprint store is not touched.
"""
from __future__ import annotations

from typing import Any, Dict, List, Sequence

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.checks import fingerprint
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf


def _read(bp: Blueprint) -> List[str]:
    path = fingerprint.lock_path(bp.root)
    return read_text_lf(path).split("\n") if path.is_file() else []


def _patterns(lines: Sequence[str]) -> List[str]:
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]


def lock(bp: Blueprint, state: Dict[str, Any], area: str, files: Sequence[str]) -> bool:
    """Remember the hashes of ``files`` and add them to ``.lock-tests``. Returns True when the lock file changed."""
    info = state.setdefault("lock", {"existed": None, "lockAll": False, "added": []})
    path = fingerprint.lock_path(bp.root)
    state.setdefault("locked", {})[area] = {rel: fingerprint.hash_file(bp.root / rel) for rel in sorted(files)}
    exists = path.is_file()
    if info["existed"] is None:
        info["existed"] = exists
        info["lockAll"] = exists and not _patterns(_read(bp))
    if info["lockAll"]:
        return False
    lines = _read(bp)
    present = set(_patterns(lines))
    new = [rel for rel in sorted(files) if rel not in present]
    if not new and exists:
        return False
    kept = [line for line in lines if line.strip()]
    atomic_write_text(path, "\n".join(kept + new) + "\n")
    info["added"] = sorted(set(info["added"]) | set(new))
    return True


def unlock(bp: Blueprint, state: Dict[str, Any]) -> bool:
    """Remove this run's lock entries (and the file when the run created it and nothing is left)."""
    info = state.get("lock") or {}
    added = set(info.get("added") or [])
    path = fingerprint.lock_path(bp.root)
    if not path.is_file() or not added:
        return False
    lines = [line for line in _read(bp) if line.strip() and line.strip() not in added]
    if not _patterns(lines) and info.get("existed") is False:
        path.unlink()
    else:
        atomic_write_text(path, ("\n".join(lines) + "\n") if lines else "")
    info["added"] = []
    return True


def changed_files(bp: Blueprint, state: Dict[str, Any]) -> List[str]:
    """Locked test files of this run that were changed or deleted: ``["<file> changed", ...]``."""
    problems = []  # type: List[str]
    for area, files in sorted((state.get("locked") or {}).items()):
        for rel, expected in sorted(files.items()):
            digest = fingerprint.hash_file(bp.root / rel)
            if digest is None:
                problems.append("%s deleted (locked in %s)" % (rel, area))
            elif digest != expected:
                problems.append("%s changed (locked in %s)" % (rel, area))
    return problems
