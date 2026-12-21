"""``migrate``: apply the migration steps in order, replace the managed block of the rulebook, with a backup."""
from __future__ import annotations

import os
import shutil
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from sdd_amber import PLUGIN_ROOT, SUPPORTED_FORMAT_VERSION
from sdd_amber.blueprint import config as cfg, index as index_mod, rulebook
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.migrate import steps
from sdd_amber.platform.fsio import atomic_write_text, read_text, read_text_lf

TEMPLATE_README = PLUGIN_ROOT / "templates" / "blueprint" / "README.md"


class MigrateError(Exception):
    def __init__(self, code: str, message: str, exit_code: int = 1) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.exit_code = exit_code


def make_backup(root: Path, stamp: Optional[str] = None) -> Path:
    """Copy ``.amber/`` without ``.state/`` and ``inbox/archive/`` to ``.amber/.state/backup-<timestamp>/``."""
    amber = Path(root) / ".amber"
    base = amber / ".state" / ("backup-" + (stamp or datetime.now().strftime("%Y%m%d-%H%M%S")))
    target = base
    number = 2
    while target.exists():
        target = Path(str(base) + "-%d" % number)
        number += 1
    archive = amber / "inbox" / "archive"

    def ignore(directory: str, names: List[str]) -> List[str]:
        skipped = []
        for name in names:
            full = Path(directory) / name
            if full == amber / ".state" or full == archive:
                skipped.append(name)
        return skipped
    shutil.copytree(str(amber), str(target), ignore=ignore)
    return target


def readme_state(root: Path) -> Dict[str, Any]:
    """Compare the managed block of the project's rulebook with the one the plugin ships."""
    path = Path(root) / ".amber" / "README.md"
    shipped = rulebook.managed_block(read_text_lf(TEMPLATE_README))
    if not path.is_file():
        return {"state": "missing-file", "shipped": shipped, "text": None}
    text = read_text_lf(path)
    current = rulebook.managed_block(text)
    if current is None or shipped is None:
        return {"state": "missing-block", "shipped": shipped, "text": text}
    return {"state": "current" if current == shipped else "outdated", "shipped": shipped, "text": text,
            "current": current}


def replace_managed(text: str, shipped: str) -> str:
    match = rulebook.MANAGED_START_RE.search(text)
    end = text.find(rulebook.MANAGED_END)
    return text[:match.start()] + shipped + text[end + len(rulebook.MANAGED_END):]


def _write_notes(bp: Blueprint, notes: List[str], day: str) -> Optional[str]:
    if not notes:
        return None
    path = bp.inbox_dir / ("migrate-%s.md" % day)
    body = "".join("- %s\n" % note for note in notes)
    if path.is_file():
        previous, newline = read_text(path)
        atomic_write_text(path, previous.rstrip("\n") + "\n" + body, newline)
    else:
        atomic_write_text(path, "---\nsource: migrate\ndate: %s\nkind: note\nareas: \n---\n\n"
                          "# Migration notes\n\nThe migration did not guess at these points; please decide.\n\n%s" % (day, body))
    return bp.rel(path)


def format_of(config: Dict[str, Any]) -> int:
    version = cfg.format_version(config)
    return 0 if version is None else version


def run(bp: Blueprint, dry_run: bool = False, today: Optional[str] = None, stamp: Optional[str] = None
        ) -> Dict[str, Any]:
    """Migrate the blueprint. Returns the ``migrate`` document body."""
    if bp.config_error is not None:
        raise MigrateError("config-broken", bp.config_error[1] + "; fix it first (sdd-amber validate)", 2)
    root = bp.root
    day = today or date.today().isoformat()
    start = format_of(bp.config)
    if start > SUPPORTED_FORMAT_VERSION:
        raise MigrateError("format-too-new", "the blueprint has format version %d but this plugin supports up to %d; "
                           "update the plugin" % (start, SUPPORTED_FORMAT_VERSION), 2)
    needed = list(range(start + 1, SUPPORTED_FORMAT_VERSION + 1))
    missing = [version for version in needed if version not in steps.STEPS]
    readme = readme_state(root)
    notes = []  # type: List[str]
    if readme["state"] == "missing-block":
        notes.append(".amber/README.md has no managed block (or the markers are damaged); the rulebook was not touched.")
    elif readme["state"] == "missing-file":
        notes.append(".amber/README.md is missing; run sdd-amber init-blueprint --repair.")
    result = {"from": start, "to": SUPPORTED_FORMAT_VERSION, "supported": SUPPORTED_FORMAT_VERSION, "dryRun": dry_run,
              "result": "current", "steps": [], "readme": readme["state"], "backup": None, "notes": notes,
              "noteFile": None, "changed": []}  # type: Dict[str, Any]
    outdated = readme["state"] == "outdated"
    if not needed and not outdated:
        result["result"] = "current" if not notes else "notes"
        if notes and not dry_run:
            result["noteFile"] = _write_notes(bp, notes, day)
            result["changed"] = [result["noteFile"]]
        return result
    if missing:
        names = ", ".join(str(v) for v in missing)
        for version in missing:
            result["steps"].append({"version": version, "status": "missing", "changes": []})
        notes.append("There is no migration step to format version %s in this plugin; the blueprint was not changed." % names)
        if not dry_run:
            result["noteFile"] = _write_notes(bp, notes, day)
            result["changed"] = [result["noteFile"]]
        result["result"] = "blocked"
        return result
    result["result"] = "planned" if dry_run else "migrated"
    planned = []  # type: List[Dict[str, Any]]
    if dry_run:
        for version in needed:
            context = steps.StepContext(root, True)
            steps.STEPS[version](context)
            planned.append({"version": version, "status": "planned", "changes": context.changes})
            notes += context.notes
        result["steps"] = planned
        if outdated:
            result["readmeChange"] = "the managed block of .amber/README.md would be replaced"
        return result
    backup = make_backup(root, stamp)
    result["backup"] = bp.rel(backup)
    changed = []  # type: List[str]
    for version in needed:
        context = steps.StepContext(root, False)
        steps.STEPS[version](context)
        config = dict(Blueprint(root).config)
        config["formatVersion"] = version
        cfg.write_config(root, config)
        changed += context.paths + [".amber/amber.json"]
        notes += context.notes
        result["steps"].append({"version": version, "status": "applied", "changes": context.changes})
    if outdated:
        readme_path = root / ".amber" / "README.md"
        text, newline = read_text(readme_path)
        atomic_write_text(readme_path, replace_managed(text, readme["shipped"]), newline)
        changed.append(".amber/README.md")
    changed += index_mod.regenerate(Blueprint(root))
    result["noteFile"] = _write_notes(bp, notes, day)
    if result["noteFile"]:
        changed.append(result["noteFile"])
    result["changed"] = sorted(set(changed))
    return result
