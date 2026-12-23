"""Fingerprints and the test lock during a rebuild.

The hash store of :mod:`sdd_amber.checks.fingerprint` is local state (``.amber/.state/fingerprints.json``, not
committed). A rebuild can continue in another clone (section 3.12), so the rebuild mirrors the store into the
committed ``rebuild-state.json`` (key ``fingerprints``) after every store, and writes the mirror back into a
missing or incomplete local store before it verifies (decision of B08).
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Sequence

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.checks import fingerprint
from sdd_amber.machine import jsonio
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf


def _local(bp: Blueprint) -> Dict[str, Any]:
    path = fingerprint.store_path(bp.root)
    try:
        data = json.loads(read_text_lf(path))
        if isinstance(data, dict):
            data.setdefault("areas", {})
            return data
    except (OSError, ValueError):
        pass
    return {"areas": {}}


def capture(bp: Blueprint, state: Dict[str, Any]) -> None:
    """Copy the local store into the state (``state["fingerprints"]``)."""
    data = _local(bp)
    state["fingerprints"] = {"areas": data.get("areas") or {}, "protected": data.get("protected")}


def restore(bp: Blueprint, state: Dict[str, Any]) -> bool:
    """Write mirrored hashes that the local store lacks. Returns True when the local store changed."""
    mirror = state.get("fingerprints") or {}
    if not mirror:
        return False
    data = _local(bp)
    changed = False
    for area, entry in (mirror.get("areas") or {}).items():
        if area not in data["areas"]:
            data["areas"][area] = entry
            changed = True
    if mirror.get("protected") and not data.get("protected"):
        data["protected"] = mirror["protected"]
        changed = True
    if changed:
        data["schemaVersion"] = 1
        atomic_write_text(fingerprint.store_path(bp.root), jsonio.dumps(data))
    return changed


def store_area(bp: Blueprint, state: Dict[str, Any], area: str) -> List[str]:
    """Store the hashes of the area's test files (none when the area has no tagged test file)."""
    restore(bp, state)
    files = fingerprint.test_files_of_area(bp, area)
    if files:
        fingerprint.store(bp, area, files)
    capture(bp, state)
    return files


def store_protected(bp: Blueprint, state: Dict[str, Any]) -> List[str]:
    restore(bp, state)
    files = fingerprint.store_protected(bp)["files"]
    capture(bp, state)
    return files


def verify(bp: Blueprint, state: Dict[str, Any]):  # -> CheckResult
    restore(bp, state)
    return fingerprint.verify(bp)


def lock_files(bp: Blueprint, files: Sequence[str]) -> bool:
    """Append files to ``.amber/.lock-tests`` (created when missing; an existing line is not repeated).
    Without files nothing is written: an empty lock file would lock every test path."""
    if not files:
        return False
    path = fingerprint.lock_path(bp.root)
    lines = read_text_lf(path).split("\n") if path.is_file() else []
    present = {line.strip() for line in lines if line.strip()}
    new = [f for f in files if f not in present]
    if not new and path.is_file():
        return False
    kept = [line for line in lines if line.strip()]
    atomic_write_text(path, "\n".join(kept + new) + "\n")
    return True


def unlock(bp: Blueprint) -> bool:
    path = fingerprint.lock_path(bp.root)
    if path.is_file():
        path.unlink()
        return True
    return False


def failures(result: Any) -> List[str]:
    return ["%s %s" % (item["id"], item["detail"]) for item in result.items if item["state"] == "fail"]
