"""Test fingerprints (section 8.4 ``fingerprint``): SHA-256 of test files and protected files.

The store is ``.amber/.state/fingerprints.json`` (D-record: local state, writes denied by the guard).
Library for the rebuild gates: :func:`store`, :func:`store_protected`, :func:`verify`.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.checks.result import FAIL, PASS, UNVERIFIED, CheckResult
from sdd_amber.machine import jsonio
from sdd_amber.platform import globbing
from sdd_amber.platform.fsio import atomic_write_text
from sdd_amber.platform.testresults import compile_tag_pattern, rules_in_text

TEST_CONFIG_KEYS = ("testPaths", "testCommand", "testReport", "testRuleTagPattern")
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox", ".amber"}


class FingerprintError(Exception):
    def __init__(self, code: str, message: str, ref: Optional[str] = None) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.ref = ref


def store_path(root: Path) -> Path:
    return Path(root) / ".amber" / ".state" / "fingerprints.json"


def lock_path(root: Path) -> Path:
    return Path(root) / ".amber" / ".lock-tests"


def hash_file(path: Path) -> Optional[str]:
    """SHA-256 of a file; CRLF is normalised to LF so that a checkout with other line endings still matches."""
    try:
        with open(str(path), "rb") as handle:
            data = handle.read()
    except OSError:
        return None
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def _load(root: Path) -> Dict[str, Any]:
    try:
        with open(str(store_path(root)), encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict):
            data.setdefault("areas", {})
            return data
    except (OSError, ValueError):
        pass
    return {"areas": {}}


def _save(root: Path, data: Dict[str, Any]) -> None:
    data["schemaVersion"] = 1
    atomic_write_text(store_path(root), jsonio.dumps(data))


def walk_files(root: Path, patterns: Sequence[str]) -> List[str]:
    """Project-relative files (forward slashes) matching any of ``patterns``."""
    found = []  # type: List[str]
    root = Path(root)
    for current, dirs, files in os.walk(str(root)):
        dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS)
        for name in sorted(files):
            rel = os.path.relpath(os.path.join(current, name), str(root)).replace(os.sep, "/")
            if globbing.match_any(patterns, rel):
                found.append(rel)
    return found


def test_files_of_area(bp: Blueprint, area: str) -> List[str]:
    """Test files (under ``testPaths``) that carry a tag of a rule of ``area``."""
    config = bp.config
    regex = compile_tag_pattern(config.get("testRuleTagPattern"))
    result = []  # type: List[str]
    for rel in walk_files(bp.root, config.get("testPaths") or []):
        try:
            with open(str(bp.root / rel), encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except OSError:
            continue
        if any(bp.owner_of_rule(rule) == area for rule in rules_in_text(regex, text)):
            result.append(rel)
    return result


def store(bp: Blueprint, area: str, files: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """Store the hashes of the test files of ``area`` (the files carrying its rule tags unless ``files`` is given)."""
    if area not in bp.specs:
        raise FingerprintError("unknown-area", "no area or layer named %r" % area, "area:" + area)
    names = sorted(set(files)) if files is not None else test_files_of_area(bp, area)
    if not names:
        raise FingerprintError("no-test-files", "no test file with a tag of a rule of %s was found" % area,
                               "area:" + area)
    hashes = {}  # type: Dict[str, str]
    for rel in names:
        digest = hash_file(bp.root / rel)
        if digest is None:
            raise FingerprintError("file-missing", "cannot read %s" % rel, "file:" + rel)
        hashes[rel] = digest
    data = _load(bp.root)
    data["areas"][area] = {"storedAt": jsonio.now_iso(), "files": hashes}
    _save(bp.root, data)
    return {"area": area, "files": sorted(hashes)}


def test_config_hash(config: Dict[str, Any]) -> str:
    body = {key: config.get(key) for key in TEST_CONFIG_KEYS}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def protected_patterns(config: Dict[str, Any]) -> List[str]:
    rebuild = config.get("rebuild")
    items = rebuild.get("protectedPaths") if isinstance(rebuild, dict) else None
    return [str(item) for item in items] if isinstance(items, list) else []


def store_protected(bp: Blueprint) -> Dict[str, Any]:
    """Store the hashes of the ``rebuild.protectedPaths`` files and of the test-related keys of ``amber.json``."""
    names = walk_files(bp.root, protected_patterns(bp.config))
    hashes = {rel: hash_file(bp.root / rel) for rel in names}
    data = _load(bp.root)
    data["protected"] = {"storedAt": jsonio.now_iso(), "files": hashes, "config": test_config_hash(bp.config)}
    _save(bp.root, data)
    return {"files": sorted(hashes)}


def locked_patterns(root: Path, test_paths: Sequence[str]) -> Optional[List[str]]:
    """Patterns of ``.lock-tests`` (an empty file locks ``test_paths``); ``None`` when the file does not exist."""
    path = lock_path(root)
    if not path.is_file():
        return None
    with open(str(path), encoding="utf-8", errors="replace") as handle:
        lines = [line.strip() for line in handle.read().split("\n")]
    patterns = [line for line in lines if line and not line.startswith("#")]
    return patterns or list(test_paths)


def verify(bp: Blueprint, area: Optional[str] = None) -> CheckResult:
    """Compare everything stored with the files now: changed, deleted and (for locked globs) added files fail."""
    result = CheckResult("fingerprint")
    data = _load(bp.root)
    areas = data.get("areas") or {}
    protected = data.get("protected")
    if area is not None and area not in areas:
        return result.unverified_all("no fingerprint stored for %s" % area)
    if not areas and not protected:
        return result.unverified_all("no fingerprint stored yet (run: sdd-amber fingerprint --store <area>)")
    known = set()  # type: set
    selected = [area] if area else sorted(areas)
    for name in sorted(areas):
        known.update(areas[name].get("files", {}))
    for name in selected:
        for rel, expected in sorted((areas[name].get("files") or {}).items()):
            digest = hash_file(bp.root / rel)
            if digest is None:
                result.add(rel, FAIL, "deleted", area=name, kind="deleted")
            elif digest != expected:
                result.add(rel, FAIL, "changed", area=name, kind="changed")
            else:
                result.add(rel, PASS, "unchanged", area=name, kind="ok")
    if protected and area is None:
        for rel, expected in sorted((protected.get("files") or {}).items()):
            digest = hash_file(bp.root / rel)
            if digest is None:
                result.add(rel, FAIL, "protected file deleted", kind="deleted")
            elif digest != expected:
                result.add(rel, FAIL, "protected file changed", kind="changed")
            else:
                result.add(rel, PASS, "unchanged", kind="ok")
        if test_config_hash(bp.config) != protected.get("config"):
            result.add("amber.json", FAIL, "test-related keys changed (%s)" % ", ".join(TEST_CONFIG_KEYS),
                       kind="changed")
        else:
            result.add("amber.json", PASS, "unchanged", kind="ok")
    patterns = locked_patterns(bp.root, bp.config.get("testPaths") or [])
    if patterns is not None and area is None:
        protected_known = set((protected or {}).get("files", {}))
        for rel in walk_files(bp.root, patterns):
            if rel not in known and rel not in protected_known:
                result.add(rel, FAIL, "added", kind="added")
    return result
