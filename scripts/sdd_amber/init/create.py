"""``init-blueprint``, ``area add`` and ``layer add``: create standard files from ``templates/``."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional

from sdd_amber import PLUGIN_ROOT
from sdd_amber.blueprint import config as cfg, index as index_mod, overview as overview_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.init.templating import render
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

TEMPLATES = PLUGIN_ROOT / "templates"
BLUEPRINT_TEMPLATE = TEMPLATES / "blueprint"
RECORDS = TEMPLATES / "records"
STANDARD_AREAS = ("data", "api", "integrations")
DEFAULT_LAYERS = ("design", "tech", "copy", "operations", "docs", "linting")
TODO_DESCRIPTION = "TODO: one-line description"
TODO_KEYWORDS = "TODO: keywords"
NO_DESCRIPTION = "Not described yet. Say what the software does, for whom, and which problem it solves."


class CreateError(Exception):
    """A request that cannot be fulfilled; ``code`` is the error code of the JSON error document."""

    def __init__(self, code: str, message: str) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message


def title_of(name: str) -> str:
    return name.replace("-", " ").capitalize()


def _record(name: str) -> str:
    return read_text_lf(RECORDS / name)


def render_spec(kind: str, ident: str, purpose: str) -> str:
    template = _record("spec-area.md" if kind == "area" else "spec-layer.md")
    return render(template, {"id": ident, "title": title_of(ident), "purpose": purpose, "out_of_scope": "None."})


def empty_index() -> str:
    return _record("decisions-index.md")


def _write_missing(root: Path, files: Dict[str, str], changed: List[str]) -> None:
    for rel, content in files.items():
        path = root / rel
        if not path.exists():
            atomic_write_text(path, content)
            changed.append(rel)


def _template_files() -> Dict[str, str]:
    """Every file of ``templates/blueprint`` (relative path under the project root -> content), unrendered."""
    files = {}
    for current, _dirs, names in os.walk(str(BLUEPRINT_TEMPLATE)):
        for name in names:
            full = Path(current) / name
            rel = os.path.relpath(str(full), str(BLUEPRINT_TEMPLATE)).replace(os.sep, "/")
            files[".amber/" + rel] = read_text_lf(full)
    return files


def ensure_import_folder(root: Path) -> List[str]:
    """Create ``.amber/rebuild/`` with the explained import folder where it is missing (init-26)."""
    changed = []  # type: List[str]
    files = {rel: text for rel, text in _template_files().items() if rel.startswith(".amber/rebuild/")}
    _write_missing(Path(root), files, changed)
    return changed


def init_blueprint(root: Path, project_name: Optional[str] = None, description: Optional[str] = None,
                   repair: bool = False) -> Dict[str, object]:
    """Create ``.amber/`` from the templates. Never overwrites a file.

    Returns ``{"created": bool, "existed": bool, "changed": [paths]}``. If ``.amber/amber.json`` exists and
    ``repair`` is false nothing is done. With ``repair`` only missing standard files are added.
    """
    root = Path(root)
    existed = (root / ".amber" / "amber.json").is_file()
    changed = []  # type: List[str]
    if existed and not repair:
        return {"created": False, "existed": True, "changed": changed}
    files = _template_files()
    readme_template = files.pop(".amber/README.md")
    overview_template = files.pop(".amber/behavior/overview.md")
    if existed or (root / ".amber").exists():
        # Standard files for what the blueprint already declares (repair): extra layers and areas.
        bp = Blueprint(root)
        extra_layers = list(bp.layer_ids) if bp.layer_ids else list(DEFAULT_LAYERS)
        names = list(dict.fromkeys(list(extra_layers) + bp.layer_folders))
        for name in names:
            if cfg.valid_id(name) is None and name not in DEFAULT_LAYERS:
                files[".amber/layers/%s/spec.md" % name] = render_spec("layer", name, "TODO: what this layer records.")
                files[".amber/layers/%s/decisions/index.md" % name] = empty_index()
        area_names = list(dict.fromkeys([r.area for r in bp.overview.rows] + bp.area_folders))
        for name in area_names:
            if cfg.valid_id(name) is None and name not in STANDARD_AREAS:
                files[".amber/behavior/%s/spec.md" % name] = render_spec(
                    "area", name, "TODO: what this area is for and whose problem it solves.")
                files[".amber/behavior/%s/decisions/index.md" % name] = empty_index()
    _write_missing(root, files, changed)
    name = project_name or root.name or "Project"
    overview_path = root / ".amber" / "behavior" / "overview.md"
    if not overview_path.exists():
        atomic_write_text(overview_path, render(overview_template, {
            "project_name": name, "what_and_why": description or NO_DESCRIPTION, "area_rows": ""}))
        changed.append(".amber/behavior/overview.md")
    readme_path = root / ".amber" / "README.md"
    if not readme_path.exists():
        bp = Blueprint(root)
        atomic_write_text(readme_path, render(readme_template, {"areas_and_layers": index_mod.areas_and_layers(bp)}))
        changed.append(".amber/README.md")
    if not existed:
        generated = _refresh(root)
    else:  # repair: only the audit index (a repair changes no existing standard file)
        from sdd_amber.audit import index as audit_index
        generated = audit_index.write_index(Blueprint(root))
    changed += [path for path in generated if path not in changed]
    return {"created": not existed, "existed": existed, "changed": sorted(changed)}


def add_area(bp: Blueprint, name: str, description: Optional[str] = None, keywords: Optional[str] = None) -> List[str]:
    """``area add``: folder with the standard files, overview row, regenerated files. Returns changed paths."""
    reason = cfg.valid_id(name)
    if reason:
        raise CreateError("invalid-id", "area name %r %s" % (name, reason))
    if name in bp.area_folders or name in bp.layer_folders or name in bp.layer_ids:
        raise CreateError("id-exists", "%r already exists as an area or layer" % name)
    path = bp.behavior_dir / "overview.md"
    if not path.is_file():
        raise CreateError("overview-missing", "behavior/overview.md is missing")
    changed = []  # type: List[str]
    files = {
        ".amber/behavior/%s/spec.md" % name: render_spec("area", name, "TODO: what this area is for and whose "
                                                                      "problem it solves."),
        ".amber/behavior/%s/decisions/index.md" % name: empty_index(),
    }
    _write_missing(bp.root, files, changed)
    text = read_text_lf(path)
    atomic_write_text(path, overview_mod.add_row_text(text, name, description or TODO_DESCRIPTION,
                                                      keywords or TODO_KEYWORDS))
    changed.append(".amber/behavior/overview.md")
    return changed + _refresh(bp.root)


def add_layer(bp: Blueprint, name: str, purpose: Optional[str] = None) -> List[str]:
    """``layer add``: folder with the standard files, registered in ``amber.json``, README block refreshed."""
    reason = cfg.valid_id(name)
    if reason:
        raise CreateError("invalid-id", "layer name %r %s" % (name, reason))
    if name in bp.area_folders or name in bp.layer_folders or name in bp.layer_ids:
        raise CreateError("id-exists", "%r already exists as an area or layer" % name)
    if bp.config_error:
        raise CreateError("config-invalid", bp.config_error[1])
    changed = []  # type: List[str]
    files = {
        ".amber/layers/%s/spec.md" % name: render_spec("layer", name, purpose or "TODO: what this layer records."),
        ".amber/layers/%s/decisions/index.md" % name: empty_index(),
    }
    _write_missing(bp.root, files, changed)
    data = dict(bp.config)
    data["layers"] = list(bp.layer_ids) + [name]
    cfg.write_config(bp.root, data)
    changed.append(".amber/amber.json")
    return changed + _refresh(bp.root)


def _refresh(root: Path) -> List[str]:
    """Run ``index`` on a freshly loaded blueprint; returns the files it changed."""
    return index_mod.regenerate(Blueprint(root))
