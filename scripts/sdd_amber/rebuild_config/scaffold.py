"""``rebuild scaffold``: create the rebuild target from ``rebuild.md`` (section 5.9, rebuild-config-11 .. -18).

* The target must not exist or must be empty, and must not contain the source project (the old code is never
  overwritten in place).
* ``.amber/`` is copied without the contents of ``inbox/`` (a fresh ``requests.md`` instead), without ``.state/``
  and without runtime files of an earlier rebuild; ``rebuild.md`` and ``audit/`` are copied unchanged.
* ``CHANGELOG.md`` is copied when it exists; ``CLAUDE.md``/``AGENTS.md`` get the reference blocks.
* Every ``implemented`` and ``shortcut`` rule (and fixed requirement) becomes ``planned`` with ``Since: —``; the
  original values are remembered in a *seed* ``rebuild-state.json`` (``originalStatus``), from which the first
  ``rebuild next`` creates the run. The CLI restores them when a rule is ticked.
* With ``layers/tech: free`` the technology-specific settings of the target's ``amber.json`` are cleared.
* No source code, tests or ``docs/`` are copied.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Dict, List

from sdd_amber import PLUGIN_ROOT
from sdd_amber.blueprint import config as cfg, index as index_mod, spec as spec_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.init import refblocks
from sdd_amber.machine import jsonio
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf
from sdd_amber.rebuild_config import model

RUNTIME_FILES = ("rebuild-state.json", "rebuild-progress.md", "rebuild-verdicts.json", "progress.json",
                 ".lock-tests", ".guard-canary", "status.json")
SKIPPED_FOLDERS = (".state", "inbox")
TECH_KEYS_CLEARED = {"areaPaths": {}, "testPaths": [], "testCommand": None, "testReport": None, "lintRules": [],
                     "lintCheckCommand": None, "goldenCommand": None, "apiExportCommand": None}
RESETTABLE = ("implemented", "shortcut")


class ScaffoldError(Exception):
    def __init__(self, code: str, message: str, exit_code: int = 1) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.exit_code = exit_code


def resolve_target(source_root: Path, target: str) -> Path:
    path = Path(os.path.expanduser(target))
    if not path.is_absolute():
        path = Path(source_root) / path
    return Path(os.path.normpath(str(path)))


def _inside(child: Path, parent: Path) -> bool:
    child_text = os.path.normcase(os.path.realpath(str(child)))
    parent_text = os.path.normcase(os.path.realpath(str(parent)))
    return child_text == parent_text or child_text.startswith(parent_text.rstrip("\\/") + os.sep)


def check_target(source_root: Path, target: Path) -> None:
    """Refuse a target that exists and is not empty, or that contains the source project."""
    if _inside(source_root, target):
        raise ScaffoldError("rebuild-target", "the target %s contains the source project %s; choose a new directory "
                            "(the old code is never overwritten in place)" % (target, source_root))
    if target.exists():
        if not target.is_dir():
            raise ScaffoldError("rebuild-target", "the target %s exists and is not a directory" % target)
        if any(target.iterdir()):
            raise ScaffoldError("rebuild-target", "the target %s exists and is not empty" % target)


def _copy_amber(source: Path, target: Path) -> None:
    def ignore(folder: str, names: List[str]) -> List[str]:
        if os.path.normcase(os.path.realpath(folder)) != os.path.normcase(os.path.realpath(str(source))):
            return ["__pycache__"] if "__pycache__" in names else []
        return [n for n in names if n in RUNTIME_FILES or n in SKIPPED_FOLDERS or n.startswith(".tmp-")]
    shutil.copytree(str(source), str(target), ignore=ignore)
    inbox = target / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    template = PLUGIN_ROOT / "templates" / "blueprint" / "inbox" / "requests.md"
    atomic_write_text(inbox / "requests.md", read_text_lf(template))


def reset_statuses(bp: Blueprint) -> Dict[str, Dict[str, str]]:
    """Set implemented and shortcut entries to planned with ``Since: —``; returns the original values by ID."""
    original = {}  # type: Dict[str, Dict[str, str]]
    for item in bp.specs.values():
        edits = {}  # type: Dict[int, Dict[int, str]]
        for entry in item.entries:
            if entry.status in RESETTABLE:
                original[entry.id] = {"status": entry.status, "since": entry.since}
                edits[entry.line] = {2: "planned", 3: spec_mod.DASH}
        if edits:
            spec_mod.rewrite_rows(item.path, edits)
    return original


def scaffold(source_bp: Blueprint, data: Dict[str, Any]) -> Dict[str, Any]:
    """Create the target. Returns ``{target, reset, cleared, files}``."""
    target = resolve_target(source_bp.root, data["options"]["target"])
    check_target(source_bp.root, target)
    target.mkdir(parents=True, exist_ok=True)
    _copy_amber(source_bp.amber, target / ".amber")
    files = [".amber/"]
    changelog = source_bp.root / "CHANGELOG.md"
    if changelog.is_file():
        shutil.copy2(str(changelog), str(target / "CHANGELOG.md"))
        files.append("CHANGELOG.md")
    files += refblocks.write_reference_blocks(target)
    target_bp = Blueprint(target)
    original = reset_statuses(target_bp)
    cleared = []  # type: List[str]
    if model.tech_free(data):
        config, error = cfg.read_config(target)
        if config is not None:
            for key, value in TECH_KEYS_CLEARED.items():
                config[key] = value
            config["lintOnEdit"] = False
            cfg.write_config(target, config)
            cleared = sorted(TECH_KEYS_CLEARED) + ["lintOnEdit"]
    seed = jsonio.document("rebuild-state", {"kind": "rebuild", "originalStatus": original})
    atomic_write_text(target / ".amber" / "rebuild-state.json", jsonio.dumps(seed))
    index_mod.regenerate(Blueprint(target))
    return {"target": str(target), "reset": sorted(original), "cleared": cleared, "files": files}
