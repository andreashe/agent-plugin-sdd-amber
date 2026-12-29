"""``rebuild import``: turn an export in ``.amber/rebuild/import/`` into a project that is ready for ``rebuild``.

The new blueprint is prepared and validated in a temporary folder (:func:`_stage`) and only then put in place
(:func:`_install`), so an import that fails leaves the project unchanged. What the user is not asked gets a default
(:func:`defaults`) that ends up in ``.amber/rebuild.md``.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from sdd_amber import SUPPORTED_FORMAT_VERSION
from sdd_amber.blueprint import config as cfg, index as index_mod, spec as spec_mod, validate as validate_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.init import create, refblocks
from sdd_amber.machine import jsonio
from sdd_amber.machine.validator import validate_named
from sdd_amber.migrate import run as migrate_run
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf
from sdd_amber.rebuild_config import aspects as aspects_mod, model
from sdd_amber.rebuild_config.export import BLUEPRINT, CHANGELOG, CONTENTS, FOLDER, IMPORT_FOLDER, INBOX, MANIFEST
from sdd_amber.runs import clock, live

CHOICES = "choices.md"
FOLDER_PAGE = "README.md"
# what stays in the project's .amber/ when the blueprint is replaced
KEPT = {".state", "inbox", "rebuild", "status.json", "progress.json", "runtime-session-id"}
TECH_KEYS_CLEARED = {"areaPaths": {}, "testPaths": [], "testCommand": None, "testReport": None, "lintRules": [],
                     "lintCheckCommand": None, "goldenCommand": None, "apiExportCommand": None}
RESETTABLE = ("implemented", "shortcut")
HOW_TO = ("In the old project run /sdd-amber:rebuild-export, copy the content of its folder %s into %s of this "
          "project, then run /sdd-amber:rebuild-import here." % (FOLDER, IMPORT_FOLDER))


class ImportFailed(Exception):
    def __init__(self, code: str, message: str) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message


# --- reading the import folder ------------------------------------------------------------------------------------

def import_folder(root: Path) -> Path:
    return Path(root) / ".amber" / "rebuild" / "import"


def find_export(root: Path) -> Path:
    """The folder with ``manifest.json``: the import folder or one folder directly inside it."""
    base = import_folder(root)
    candidates = [base] + sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []
    found = [p for p in candidates if (p / MANIFEST).is_file()]
    if not found:
        raise ImportFailed("import-empty", "there is no export in %s. %s" % (IMPORT_FOLDER, HOW_TO))
    if len(found) > 1:
        names = ", ".join("%s/%s" % (IMPORT_FOLDER, p.name) if p != base else IMPORT_FOLDER for p in found)
        raise ImportFailed("import-ambiguous", "there is more than one export (%s); keep only one" % names)
    return found[0]


def read_manifest(folder: Path) -> Dict[str, Any]:
    try:
        data = json.loads(read_text_lf(folder / MANIFEST))
    except (OSError, ValueError) as exc:
        raise ImportFailed("import-invalid", "%s cannot be read: %s" % (MANIFEST, exc))
    problems = validate_named(data, "rebuild-export")
    if not (folder / BLUEPRINT / "amber.json").is_file():
        problems.append("the folder %s/ is missing or incomplete" % BLUEPRINT)
    if problems:
        raise ImportFailed("import-invalid", "the export is damaged: %s. Export and copy it again."
                           % "; ".join(problems[:5]))
    return data


def material(root: Path) -> List[str]:
    """What the user added to the import folder (and ``choices.md``), as project-relative paths."""
    base = import_folder(root)
    if not base.is_dir():
        return []
    exports = [p for p in [base] + [c for c in base.iterdir() if c.is_dir()] if (p / MANIFEST).is_file()]
    skipped = [folder / name for folder in exports for name in CONTENTS] + [base / FOLDER_PAGE]
    found = []
    for path in sorted(base.rglob("*")):
        if path.is_file() and not any(path == s or s in path.parents for s in skipped):
            found.append(path.relative_to(Path(root)).as_posix())
    return found


def project_state(bp: Blueprint) -> Dict[str, Any]:
    rules, decisions, events = len(bp.all_entries()), len(bp.decisions), len(bp.events)
    return {"empty": not (rules or decisions or events), "rules": rules, "decisions": decisions, "events": events}


def defaults(manifest: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    models = config.get("models") if isinstance(config.get("models"), dict) else {}
    chosen = {key: models.get(key) for key in model.MODEL_KEYS}
    chosen["verify"] = chosen["verify"] or models.get("judge")
    return {"models": {key: value or "inherit" for key, value in chosen.items()}, "oldCode": "none",
            "buildOrder": list(manifest["buildOrder"]), "pauseAfterArchitect": False, "reviewAtEnd": True}


def _export_config(folder: Path) -> Dict[str, Any]:
    try:
        data = json.loads(read_text_lf(folder / BLUEPRINT / "amber.json"))
    except (OSError, ValueError) as exc:
        raise ImportFailed("import-invalid", "blueprint/amber.json cannot be read: %s" % exc)
    if (cfg.format_version(data) or 0) > SUPPORTED_FORMAT_VERSION:
        raise ImportFailed("import-too-new", "the export was written by a newer plugin (format %s, supported %d); "
                           "update the plugin" % (data.get("formatVersion"), SUPPORTED_FORMAT_VERSION))
    return data


def check(bp: Blueprint) -> Dict[str, Any]:
    """What the skill shows before its one question. Writes nothing."""
    folder = find_export(bp.root)
    manifest = read_manifest(folder)
    config = _export_config(folder)
    _guard(bp, manifest)
    return jsonio.document("rebuild-import-check", {
        "folder": bp.rel(folder),
        "export": {key: manifest[key] for key in ("name", "source", "sourceVersion", "created", "blueprintFormat")},
        "aspects": manifest["aspects"], "openInbox": manifest["openInbox"], "shortcuts": manifest["shortcuts"],
        "material": material(bp.root), "project": project_state(bp), "defaults": defaults(manifest, config)})


def _guard(bp: Blueprint, manifest: Dict[str, Any]) -> None:
    here = os.path.normcase(os.path.realpath(str(bp.root)))
    if os.path.normcase(os.path.realpath(manifest["source"])) == here:
        raise ImportFailed("import-same-project", "this is the project the export came from. A rebuild runs in a new "
                           "project: create an empty folder, run /sdd-amber:init there and copy the export into its %s"
                           % IMPORT_FOLDER)
    for kind, state in live.runs(bp.root):
        if kind == "rebuild" or state.get("state") == "running":
            raise ImportFailed("import-run-exists", "this project has a %s run (%s). Finish it and archive it with "
                               "`sdd-amber %s` first" % (kind, state.get("state"),
                                                         "rebuild clean" if kind == "rebuild" else "implement abort"))


# --- preparing aside ------------------------------------------------------------------------------------------------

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


def _clear_tech(root: Path) -> List[str]:
    config = dict(Blueprint(root).config)
    config.update(json.loads(json.dumps(TECH_KEYS_CLEARED)), lintOnEdit=False)
    cfg.write_config(root, config)
    return sorted(TECH_KEYS_CLEARED) + ["lintOnEdit"]


def _stage(folder: Path, stage: Path, config: Dict[str, Any]) -> Dict[str, Any]:
    """Build the new ``.amber/`` in ``stage``: copy, migrate, reset, validate."""
    shutil.copytree(str(folder / BLUEPRINT), str(stage / ".amber"))
    (stage / ".amber" / "inbox").mkdir(exist_ok=True)
    refblocks.write_reference_blocks(stage)
    try:
        migrated = migrate_run.run(Blueprint(stage))
    except migrate_run.MigrateError as exc:
        raise ImportFailed("import-invalid", exc.message)
    if migrated["result"] == "blocked":
        raise ImportFailed("import-invalid", "; ".join(migrated["notes"]))
    bp = Blueprint(stage)
    problems = model.semantic_problems(config, bp.area_folders, bp.layer_folders)
    if problems:
        raise ImportFailed("import-choice", "; ".join(problems))
    original = reset_statuses(bp)
    cleared = _clear_tech(stage) if model.tech_free(config) else []
    index_mod.regenerate(Blueprint(stage))
    errors = validate_mod.errors_of(validate_mod.validate(Blueprint(stage)))
    if errors:
        raise ImportFailed("import-invalid", "the exported blueprint has errors: %s. Fix them in the old project and "
                           "export it again." % "; ".join("%s (%s)" % (e.message, e.path) for e in errors[:5]))
    return {"original": original, "cleared": cleared}


def _config(manifest: Dict[str, Any], exported: Dict[str, Any], layers: List[str], answers: Dict[str, Any]
            ) -> Dict[str, Any]:
    """The JSON form of ``rebuild.md`` from the answers and the defaults."""
    change = answers.get("change") or {}
    known = [item["id"] for item in manifest["aspects"]]
    unknown = [name for name in change if name not in known]
    if unknown:
        raise ImportFailed("import-choice", "unknown aspect %s; the export has: %s" % (", ".join(unknown),
                                                                                       ", ".join(known)))
    chosen = aspects_mod.layer_choices(layers, manifest["aspects"], change)
    values = defaults(manifest, exported)
    values["models"] = dict(values["models"], **(answers.get("models") or {}))
    values.update({key: answers[key] for key in ("oldCode", "buildOrder", "pauseAfterArchitect", "reviewAtEnd")
                   if key in answers})
    if values["oldCode"] != "none" and not Path(manifest["source"]).is_dir():
        raise ImportFailed("import-old-code", "the old project %s cannot be reached from here, so its code cannot be "
                           "used as reference; leave old code out" % manifest["source"])
    data = jsonio.document("rebuild-config", {
        "created": clock.today(), "blueprintFormat": SUPPORTED_FORMAT_VERSION,
        "sourceVersion": manifest["sourceVersion"], "layers": chosen, "models": values["models"],
        "options": {"source": manifest["source"], "oldCode": values["oldCode"], "target": ".",
                    "pauseAfterArchitect": values["pauseAfterArchitect"], "reviewAtEnd": values["reviewAtEnd"],
                    "shortcuts": "keep", "inboxOverride": bool(manifest["openInbox"])},
        "buildOrder": values["buildOrder"]})
    problems = validate_named(data, "rebuild-config")
    if problems:
        raise ImportFailed("import-choice", "; ".join(problems))
    return data


# --- putting it in place ----------------------------------------------------------------------------------------------

def _free_name(inbox: Path, name: str, content: bytes) -> str:
    """A name that overwrites nothing; an item imported before keeps its name. ``requests.md`` always belongs to the
    new project."""
    def usable(candidate: str) -> bool:
        path = inbox / candidate
        return not path.exists() or path.read_bytes() == content
    if name != "requests.md" and usable(name):
        return name
    candidate, number = "imported-" + name, 2
    while not usable(candidate):
        candidate = "imported-%d-%s" % (number, name)
        number += 1
    return candidate


def _merge_inbox(root: Path, sources: List[Path]) -> List[str]:
    inbox = root / ".amber" / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    placed = []
    for source in sources:
        for path in sorted(p for p in source.iterdir() if p.is_file()) if source.is_dir() else []:
            name = _free_name(inbox, path.name, path.read_bytes())
            shutil.copy2(str(path), str(inbox / name))
            placed.append(".amber/inbox/" + name)
    return placed


def _install(root: Path, stage: Path) -> None:
    amber = root / ".amber"
    for path in list(amber.iterdir()):
        if path.name in KEPT:
            continue
        shutil.rmtree(str(path)) if path.is_dir() and not path.is_symlink() else path.unlink()
    for path in (stage / ".amber").iterdir():
        if path.name in KEPT:
            continue
        if path.is_dir():
            shutil.copytree(str(path), str(amber / path.name))
        else:
            shutil.copy2(str(path), str(amber / path.name))


def _to_build(bp: Blueprint, config: Dict[str, Any]) -> int:
    """The number of rules on the rebuild's checklist: all but those of free layers, which are decided again."""
    return sum(1 for name, item in bp.specs.items() if config["layers"].get(name) != "free"
               for entry in item.entries if entry.status == "planned")


def next_steps(config: Dict[str, Any], open_inbox: List[str]) -> List[str]:
    steps = ["Optional: put more material (notes, screenshots, interface descriptions) into %s/. Edit your wishes in "
             "%s/%s and the settings in .amber/rebuild.md." % (IMPORT_FOLDER, IMPORT_FOLDER, CHOICES),
             "Optional: write new or changed behavior into .amber/inbox/requests.md and run /sdd-amber:resolve."]
    if open_inbox:
        steps.append("%d open inbox item(s) came with the export. Run /sdd-amber:resolve now if they should be part of "
                     "the rebuild, or leave them for later." % len(open_inbox))
    if config["options"]["oldCode"] == "reference-only":
        steps.append("Start Claude Code here with `claude --add-dir %s`, so that the architect can read the old code."
                     % config["options"]["source"])
    steps.append("Run /sdd-amber:rebuild in this project.")
    return steps


def run(bp: Blueprint, answers: Dict[str, Any], replace: bool = False) -> Dict[str, Any]:
    root = bp.root
    folder = find_export(root)
    manifest = read_manifest(folder)
    exported = _export_config(folder)
    _guard(bp, manifest)
    state = project_state(bp)
    if not state["empty"] and not replace:
        raise ImportFailed("import-project-not-empty", "this project already has a blueprint with content (%(rules)d "
                           "rules, %(decisions)d decisions, %(events)d audit events); nothing was changed. The import "
                           "can replace it after a backup (--replace)" % state)
    layers = [str(name) for name in exported.get("layers") or []]
    config = _config(manifest, exported, layers, answers)
    stage = Path(tempfile.mkdtemp(prefix="sdd-amber-import-"))
    try:
        prepared = _stage(folder, stage, config)
        backup = None if state["empty"] else bp.rel(migrate_run.make_backup(root))
        _install(root, stage)
        placed = _merge_inbox(root, [folder / INBOX])
        _merge_inbox(root, [stage / ".amber" / "inbox"])
    finally:
        shutil.rmtree(str(stage), ignore_errors=True)
    changed = [".amber/"] + refblocks.write_reference_blocks(root)
    create.ensure_import_folder(root)
    model.write(root, config)
    atomic_write_text(import_folder(root) / CHOICES,
                      aspects_mod.choices_text(manifest["name"], manifest["aspects"], answers.get("change") or {}))
    seed = jsonio.document("rebuild-state", {"kind": "rebuild", "originalStatus": prepared["original"],
                                             "sourceInbox": placed})
    atomic_write_text(root / ".amber" / "rebuild-state.json", jsonio.dumps(seed))
    options = config["options"]
    return {"changed": changed, "source": manifest["name"], "layers": config["layers"], "backup": backup,
            "reset": sorted(prepared["original"]),
            "toBuild": _to_build(Blueprint(root), config), "cleared": prepared["cleared"], "openInbox": placed,
            "material": material(root), "shortcuts": manifest["shortcuts"],
            "defaults": {"models": config["models"], "oldCode": options["oldCode"], "buildOrder": config["buildOrder"],
                         "pauseAfterArchitect": options["pauseAfterArchitect"], "reviewAtEnd": options["reviewAtEnd"]},
            "next": next_steps(config, placed)}


def place_changelog(root: Path) -> List[str]:
    """Put the source's changelog into the project root when the software exists (at the end of the rebuild)."""
    try:
        source = find_export(root) / CHANGELOG
    except ImportFailed:    # the user removed the export meanwhile
        return []
    if not source.is_file() or (Path(root) / CHANGELOG).exists():
        return []
    shutil.copy2(str(source), str(Path(root) / CHANGELOG))
    return [CHANGELOG]


def load_answers(path: Path) -> Dict[str, Any]:
    try:
        data = json.loads(read_text_lf(path))
    except (OSError, ValueError) as exc:
        raise ImportFailed("usage", "cannot read %s: %s" % (path, exc))
    problems = validate_named(data, "answers-rebuild-import")
    allowed = ("schema", "schemaVersion", "change", "replace", "models", "oldCode", "buildOrder",
               "pauseAfterArchitect", "reviewAtEnd")
    problems += ["unknown key %r" % key for key in data if key not in allowed] if isinstance(data, dict) else []
    if problems:
        raise ImportFailed("import-choice", "; ".join(problems))
    return data


def parse_change(values: List[str]) -> Dict[str, Optional[str]]:
    """``["language=Node.js", "design"]`` -> ``{"language": "Node.js", "design": None}``."""
    result = {}  # type: Dict[str, Optional[str]]
    for value in values:
        name, _, wish = value.partition("=")
        result[name.strip()] = " ".join(wish.split()) or None
    return result
