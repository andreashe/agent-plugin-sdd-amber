"""``rebuild export``: everything a rebuild needs in one folder, ``.amber/rebuild/export/``.

::

    START-HERE.md   the next steps for the user
    manifest.json   schema ``rebuild-export``: source, aspects, build order, open inbox items, notes
    blueprint/      ``.amber/`` without inbox, local state and files of an earlier rebuild
    inbox/          the open inbox items (only when there are any)
    CHANGELOG.md    when the project has one

The folder is written next to its final place and swapped in at the end, so a failing export keeps the earlier one.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Dict, List

from sdd_amber import plugin_version
from sdd_amber.blueprint import config as cfg, index as index_mod, validate as validate_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import jsonio
from sdd_amber.platform.fsio import atomic_write_text
from sdd_amber.rebuild_config import aspects as aspects_mod, preconditions
from sdd_amber.runs import clock, live

FOLDER = ".amber/rebuild/export"
IMPORT_FOLDER = ".amber/rebuild/import"
MANIFEST, START, BLUEPRINT, INBOX, CHANGELOG = "manifest.json", "START-HERE.md", "blueprint", "inbox", "CHANGELOG.md"
CONTENTS = (MANIFEST, START, BLUEPRINT, INBOX, CHANGELOG)
# files and folders of .amber/ that belong to this machine or to an earlier rebuild
NOT_EXPORTED = {".state", "inbox", "rebuild", "rebuild.md", "rebuild-state.json", "rebuild-progress.md",
                "rebuild-verdicts.json", "progress.json", "status.json", "runtime-session-id", ".lock-tests",
                ".guard-canary"}

START_TEXT = """# Rebuild export of {name}

Everything a rebuild of this software needs is in this folder. Next steps:

1. Create an empty folder for the **new** project and open Claude Code there.
2. Run `/sdd-amber:init`. It creates `.amber/` with the folder `.amber/rebuild/import/`.
3. Copy the **content** of this folder into `.amber/rebuild/import/` of the new project.
4. Run `/sdd-amber:rebuild-import` there. It shows what it found and asks what should change.
5. Run `/sdd-amber:rebuild` there.

You need no other file from the old project. Do not edit the files in this folder; run
`/sdd-amber:rebuild-export` again after a change in the old project.
"""


class ExportStopped(Exception):
    """The export was not written. ``errors`` lists validation errors (may be empty)."""

    def __init__(self, reason: str, errors: List[Dict[str, Any]]) -> None:
        Exception.__init__(self, reason)
        self.reason = reason
        self.errors = errors


def _open_inbox(bp: Blueprint) -> List[Path]:
    from sdd_amber.inbox import status as inbox_status
    files = list(bp.inbox_files())
    if bp.questions():
        files.append(bp.inbox_dir / "questions.md")
    if inbox_status.requests_is_pending(bp):
        files.append(bp.inbox_dir / "requests.md")
    return sorted(files)


def _copy_blueprint(source: Path, target: Path) -> None:
    top = os.path.normcase(os.path.abspath(str(source)))

    def ignore(folder: str, names: List[str]) -> List[str]:
        if os.path.normcase(os.path.abspath(folder)) != top:
            return []
        return [n for n in names if n in NOT_EXPORTED or n.startswith(".tmp-")]
    shutil.copytree(str(source), str(target), ignore=ignore)


def _manifest(bp: Blueprint, open_items: List[Path]) -> Dict[str, Any]:
    info = preconditions.informational(bp)
    return jsonio.document("rebuild-export", {
        "name": bp.root.name, "source": str(bp.root).replace("\\", "/"),
        "sourceVersion": str(bp.config.get("projectVersion") or "0.0.0"), "created": clock.today(),
        "pluginVersion": plugin_version(), "blueprintFormat": cfg.format_version(bp.config) or 0,
        "aspects": aspects_mod.detect(bp), "buildOrder": preconditions.proposed_build_order(bp),
        "openInbox": [p.name for p in open_items], "rulesWithoutTest": info["rulesWithoutTest"],
        "reviewRules": info["reviewRules"], "shortcuts": preconditions.shortcuts(bp)})


def export(root: Path) -> Dict[str, Any]:
    """Write the export. Returns the manifest plus ``changed`` (refreshed indexes and the folder)."""
    for kind, state in live.runs(root):
        if state.get("state") == "running":
            raise ExportStopped("an %s run is active; finish or pause it first (sdd-amber %s pause)" % (kind, kind), [])
    changed = index_mod.regenerate(Blueprint(root))
    bp = Blueprint(root)
    errors = [issue.to_json() for issue in validate_mod.errors_of(validate_mod.validate(bp))]
    if errors:
        raise ExportStopped("the blueprint has %d validation error(s)" % len(errors), errors)
    base = bp.amber / "rebuild"
    base.mkdir(parents=True, exist_ok=True)
    if not (base / ".gitignore").exists():
        atomic_write_text(base / ".gitignore", "export/\n")
    stage, final = base / ".tmp-export", base / "export"
    shutil.rmtree(str(stage), ignore_errors=True)
    stage.mkdir()
    try:
        _copy_blueprint(bp.amber, stage / BLUEPRINT)
        open_items = _open_inbox(bp)
        for path in open_items:
            (stage / INBOX).mkdir(exist_ok=True)
            shutil.copy2(str(path), str(stage / INBOX / path.name))
        if (bp.root / CHANGELOG).is_file():
            shutil.copy2(str(bp.root / CHANGELOG), str(stage / CHANGELOG))
        manifest = _manifest(bp, open_items)
        atomic_write_text(stage / MANIFEST, jsonio.dumps(manifest))
        atomic_write_text(stage / START, START_TEXT.replace("{name}", bp.root.name))
        if final.exists():
            shutil.rmtree(str(final))
        os.replace(str(stage), str(final))
    finally:
        shutil.rmtree(str(stage), ignore_errors=True)
    return dict(manifest, changed=changed + [FOLDER + "/"])
