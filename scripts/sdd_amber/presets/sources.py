"""Preset sources and listing (section 5.2): user presets, team presets, built-in presets, with shadowing.

* user presets: ``<amber home>/presets/`` where the amber home is ``$SDD_AMBER_HOME`` or ``~/.amber``
* team presets: the local directories of ``amber.json`` -> ``presetSources`` (the plugin never clones or fetches)
* built-in presets: ``<plugin>/presets/``
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber import PLUGIN_ROOT
from sdd_amber.machine.validator import validate_named
from sdd_amber.platform.fsio import read_text_lf

ENV_HOME = "SDD_AMBER_HOME"
SOURCE_ORDER = ("user", "team", "built-in")
REQUIRED = ("name", "layer", "version", "description")
LANGUAGE_FILE = re.compile(r"^setup\.([a-z0-9+#-]+)\.json$")


class Preset:
    """A preset folder: ``preset.json``, ``spec.md``, optional ``files/`` and ``setup.<language>.json``."""

    def __init__(self, path: Path, source: str) -> None:
        self.path = path
        self.source = source
        self.data = {}  # type: Dict[str, Any]
        self.error = None  # type: Optional[str]
        self.language_setups = {}  # type: Dict[str, Dict[str, Any]]

    @property
    def name(self) -> str:
        return str(self.data.get("name") or self.path.name)

    @property
    def layer(self) -> str:
        return str(self.data.get("layer") or "")

    @property
    def version(self) -> str:
        return str(self.data.get("version") or "")

    @property
    def description(self) -> str:
        return str(self.data.get("description") or "")

    @property
    def variant_of(self) -> Optional[str]:
        value = self.data.get("variantOf")
        return str(value) if value else None

    @property
    def setup(self) -> List[Dict[str, Any]]:
        value = self.data.get("setup")
        return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []

    @property
    def amber_json(self) -> Dict[str, Any]:
        value = self.data.get("amberJson")
        return value if isinstance(value, dict) else {}

    @property
    def spec_path(self) -> Path:
        return self.path / "spec.md"

    @property
    def files_dir(self) -> Path:
        return self.path / "files"


def home_dir(env: Optional[Dict[str, str]] = None) -> Path:
    """The amber home: ``$SDD_AMBER_HOME`` or ``~/.amber``."""
    env = os.environ if env is None else env
    value = env.get(ENV_HOME)
    return Path(value) if value else Path.home() / ".amber"


def builtin_dir() -> Path:
    return PLUGIN_ROOT / "presets"


def source_dirs(root: Path, config: Dict[str, Any], env: Optional[Dict[str, str]] = None) -> List[Tuple[str, Path]]:
    """``[(kind, directory)]`` in shadowing order; directories that do not exist are kept (they list nothing)."""
    result = [("user", home_dir(env) / "presets")]  # type: List[Tuple[str, Path]]
    for item in config.get("presetSources") or []:
        if isinstance(item, str) and item.strip():
            path = Path(os.path.expanduser(item))
            result.append(("team", path if path.is_absolute() else Path(root) / path))
    result.append(("built-in", builtin_dir()))
    return result


def check_preset(preset: Preset) -> None:
    """Fill ``preset.data`` and ``preset.error`` from the folder. The first problem is the error message."""
    file = preset.path / "preset.json"
    if not file.is_file():
        preset.error = "preset.json is missing"
        return
    try:
        data = json.loads(read_text_lf(file))
    except ValueError as exc:
        preset.error = "preset.json is not valid JSON: %s" % exc
        return
    if not isinstance(data, dict):
        preset.error = "preset.json must contain a JSON object"
        return
    preset.data = data
    for key in REQUIRED:
        if key not in data or data[key] in (None, ""):
            preset.error = "required field '%s' is missing" % key
            return
    problems = validate_named(data, "preset")
    if problems:
        preset.error = "preset.json: " + problems[0]
        return
    if data["name"] != preset.path.name:
        preset.error = "the folder name %r differs from the preset name %r" % (preset.path.name, data["name"])
        return
    if not preset.spec_path.is_file():
        preset.error = "spec.md is missing"
        return
    for entry in sorted(preset.path.glob("setup.*.json")):
        match = LANGUAGE_FILE.match(entry.name)
        if not match:
            continue
        try:
            body = json.loads(read_text_lf(entry))
        except ValueError as exc:
            preset.error = "%s is not valid JSON: %s" % (entry.name, exc)
            return
        if not isinstance(body, dict):
            preset.error = "%s must contain a JSON object" % entry.name
            return
        preset.language_setups[match.group(1)] = body


def load_all(root: Path, config: Dict[str, Any], env: Optional[Dict[str, str]] = None) -> List[Preset]:
    """Every preset folder of every source in shadowing order (valid and invalid ones)."""
    found = []  # type: List[Preset]
    for kind, directory in source_dirs(root, config, env):
        if not directory.is_dir():
            continue
        for child in sorted(directory.iterdir()):
            if child.is_dir() and not child.name.startswith("."):
                preset = Preset(child, kind)
                check_preset(preset)
                found.append(preset)
    return found


def find_preset(root: Path, config: Dict[str, Any], name: str, env: Optional[Dict[str, str]] = None) -> Optional[Preset]:
    """The preset that wins for ``name`` (first source in order); an invalid one is returned too, with its error."""
    for preset in load_all(root, config, env):
        if preset.name == name or preset.path.name == name:
            return preset
    return None


def listing(root: Path, config: Dict[str, Any], env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """The data of ``presets list``: winners with shadowed copies and variants, plus invalid presets."""
    installed = config.get("installedPresets") if isinstance(config.get("installedPresets"), dict) else {}
    winners = {}  # type: Dict[str, Dict[str, Any]]
    invalid = []  # type: List[Dict[str, Any]]
    for preset in load_all(root, config, env):
        if preset.error:
            invalid.append({"name": preset.path.name, "source": preset.source, "path": str(preset.path),
                            "error": preset.error})
            continue
        if preset.name in winners:
            winners[preset.name]["shadowed"].append({"source": preset.source, "path": str(preset.path),
                                                     "version": preset.version})
            continue
        entry = installed.get(preset.name) if isinstance(installed.get(preset.name), dict) else None
        winners[preset.name] = {
            "name": preset.name, "layer": preset.layer, "description": preset.description, "version": preset.version,
            "source": preset.source, "path": str(preset.path), "variantOf": preset.variant_of,
            "variants": [], "installed": entry is not None, "installedVersion": entry.get("version") if entry else None,
            "shadowed": []}
    for item in winners.values():
        base = item["variantOf"]
        if base and base in winners:
            winners[base]["variants"].append(item["name"])
    ordered = sorted(winners.values(), key=lambda i: (i["variantOf"] is not None and i["variantOf"] in winners,
                                                     i["layer"], i["name"]))
    return {"presets": ordered, "invalid": invalid, "sources": [{"kind": k, "path": str(p), "exists": p.is_dir()}
                                                              for k, p in source_dirs(root, config, env)]}
