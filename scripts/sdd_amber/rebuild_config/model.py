"""``.amber/rebuild.md``: strict parser, renderer and the JSON form (section 5.9).

Format: ``# Rebuild configuration``, a line ``Created: <date>   Blueprint format: <n>   Source version: <v>``, then
the sections ``## Layers``, ``## Models``, ``## Options`` (``key: value`` lines) and ``## Build order`` (a numbered
list ``1. <area>``). Every key is required; an unknown section or key is an error. Blank lines and lines that are
only an HTML comment are ignored.

The JSON form (``sdd-amber/rebuild-config``) uses camelCase option keys (``oldCode``, ``pauseAfterArchitect``,
``reviewAtEnd``, ``inboxOverride``) and plain layer IDs as ``layers`` keys (``"tech": "free"``); ``layers/tech``
is accepted on input.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from sdd_amber import PLUGIN_ROOT
from sdd_amber.blueprint.config import ALLOWED_MODELS
from sdd_amber.init.templating import render
from sdd_amber.machine import jsonio
from sdd_amber.machine.validator import validate_named
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

TITLE = "# Rebuild configuration"
SECTIONS = ("Layers", "Models", "Options", "Build order")
MODEL_KEYS = ("architect", "judge", "tests", "implement", "verify", "review")
# rebuild.md key -> (JSON key, kind)
OPTION_KEYS = [("source", "source", "text"), ("old-code", "oldCode", ("reference-only", "none")),
               ("target", "target", "text"), ("pause-after-architect", "pauseAfterArchitect", "bool"),
               ("review-at-end", "reviewAtEnd", "bool"), ("shortcuts", "shortcuts", ("keep",)),
               ("inbox-override", "inboxOverride", "bool")]
HEADER_RE = re.compile(r"^Created:\s*(\S+)\s+Blueprint format:\s*(\d+)\s+Source version:\s*(\S+)\s*$")
KEY_RE = re.compile(r"^([A-Za-z][A-Za-z0-9/_-]*)\s*:\s*(.*?)\s*$")
ORDER_RE = re.compile(r"^(\d+)\.\s+(\S+)\s*$")
ID_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
TOP_KEYS = ("schema", "schemaVersion", "created", "blueprintFormat", "sourceVersion", "layers", "models",
            "options", "buildOrder")


class ConfigError(Exception):
    """``rebuild.md`` or its JSON form is invalid; ``problems`` lists every finding (``line: message``)."""

    def __init__(self, problems: List[str], code: str = "rebuild-config") -> None:
        Exception.__init__(self, "; ".join(problems))
        self.problems = problems
        self.code = code


def config_path(root: Path) -> Path:
    return Path(root) / ".amber" / "rebuild.md"


# --- rebuild.md -> dict -----------------------------------------------------------------------------------------

def parse_text(text: str) -> Dict[str, Any]:
    """Parse the text of ``rebuild.md`` into the JSON form. Raises :class:`ConfigError` with all problems."""
    problems = []  # type: List[str]
    lines = text.replace("\r\n", "\n").split("\n")
    data = {"schema": "sdd-amber/rebuild-config", "schemaVersion": 1}  # type: Dict[str, Any]
    layers, models, options, order = {}, {}, {}, []  # type: ignore[var-annotated]
    section = None  # type: Optional[str]
    seen_sections = []  # type: List[str]
    seen_keys = set()  # type: set
    header_found = title_found = False
    expected_number = 1
    option_lookup = {key: (json_key, kind) for key, json_key, kind in OPTION_KEYS}
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or (line.startswith("<!--") and line.endswith("-->")):
            continue
        where = "line %d" % number
        if line.startswith("## "):
            name = line[3:].strip()
            if name not in SECTIONS:
                problems.append("%s: unknown section %r (allowed: %s)" % (where, name, ", ".join(SECTIONS)))
                section = "?"
            elif name in seen_sections:
                problems.append("%s: section %r appears twice" % (where, name))
                section = "?"
            else:
                seen_sections.append(name)
                section = name
            continue
        if line.startswith("# "):
            if line != TITLE or title_found:
                problems.append("%s: the title must be %r and appear once" % (where, TITLE))
            title_found = True
            continue
        if section is None:
            match = HEADER_RE.match(line)
            if match and not header_found:
                header_found = True
                data["created"], data["blueprintFormat"], data["sourceVersion"] = (
                    match.group(1), int(match.group(2)), match.group(3))
            else:
                problems.append("%s: unexpected text before the first section: %r" % (where, line))
            continue
        if section == "?":
            continue
        if section == "Build order":
            match = ORDER_RE.match(line)
            if not match:
                problems.append("%s: build order lines look like '1. <area>', found %r" % (where, line))
                continue
            if int(match.group(1)) != expected_number:
                problems.append("%s: build order number %s, expected %d" % (where, match.group(1), expected_number))
            expected_number += 1
            area = match.group(2)
            if not ID_RE.match(area):
                problems.append("%s: %r is not an area ID" % (where, area))
            elif area in order:
                problems.append("%s: area %s appears twice in the build order" % (where, area))
            else:
                order.append(area)
            continue
        match = KEY_RE.match(line)
        if not match:
            problems.append("%s: expected 'key: value', found %r" % (where, line))
            continue
        key, value = match.group(1), match.group(2)
        if (section, key) in seen_keys:
            problems.append("%s: key %r appears twice" % (where, key))
            continue
        seen_keys.add((section, key))
        if section == "Layers":
            if key == "behavior":
                if value not in ("keep (always)", "keep"):
                    problems.append("%s: behavior is always kept ('keep (always)'), found %r" % (where, value))
            elif key.startswith("layers/") and ID_RE.match(key[7:]):
                if value not in ("keep", "free"):
                    problems.append("%s: %s must be keep or free, found %r" % (where, key, value))
                else:
                    layers[key[7:]] = value
            else:
                problems.append("%s: unknown key %r in Layers (behavior or layers/<id>)" % (where, key))
        elif section == "Models":
            if key not in MODEL_KEYS:
                problems.append("%s: unknown key %r in Models (allowed: %s)" % (where, key, ", ".join(MODEL_KEYS)))
            elif value not in ALLOWED_MODELS:
                problems.append("%s: model %r is not one of %s" % (where, value, ", ".join(ALLOWED_MODELS)))
            else:
                models[key] = value
        elif section == "Options":
            if key not in option_lookup:
                problems.append("%s: unknown key %r in Options (allowed: %s)" % (
                    where, key, ", ".join(k for k, _, _ in OPTION_KEYS)))
                continue
            json_key, kind = option_lookup[key]
            if kind == "text":
                if not value:
                    problems.append("%s: %s needs a value" % (where, key))
                options[json_key] = value
            elif kind == "bool":
                if value not in ("yes", "no"):
                    problems.append("%s: %s must be yes or no, found %r" % (where, key, value))
                options[json_key] = value == "yes"
            else:
                if value not in kind:
                    problems.append("%s: %s must be %s, found %r" % (where, key, " or ".join(kind), value))
                options[json_key] = value
    if not title_found:
        problems.append("the title line %r is missing" % TITLE)
    if not header_found:
        problems.append("the line 'Created: <date>   Blueprint format: <n>   Source version: <v>' is missing")
    for name in SECTIONS:
        if name not in seen_sections:
            problems.append("section '## %s' is missing" % name)
    if "Layers" in seen_sections and ("Layers", "behavior") not in seen_keys:
        problems.append("Layers: the line 'behavior: keep (always)' is missing")
    if "Models" in seen_sections:
        for key in MODEL_KEYS:
            if ("Models", key) not in seen_keys:
                problems.append("Models: key %r is missing" % key)
    if "Options" in seen_sections:
        for key, _, _ in OPTION_KEYS:
            if ("Options", key) not in seen_keys:
                problems.append("Options: key %r is missing" % key)
    if "Build order" in seen_sections and not order:
        problems.append("Build order: the list is empty")
    if problems:
        raise ConfigError(problems)
    data.update({"layers": layers, "models": models, "options": options, "buildOrder": order})
    return jsonio.order_keys(data, TOP_KEYS)


def read(root: Path) -> Dict[str, Any]:
    """Parse ``.amber/rebuild.md``. Raises :class:`ConfigError` (code ``rebuild-config-missing`` when absent)."""
    path = config_path(root)
    if not path.is_file():
        raise ConfigError([".amber/rebuild.md is missing (run /sdd-amber:rebuild-config in the source project)"],
                          "rebuild-config-missing")
    return parse_text(read_text_lf(path))


# --- JSON -> dict -------------------------------------------------------------------------------------------------

def from_json(data: Any) -> Dict[str, Any]:
    """Check a JSON document (schema plus unknown keys) and return the normalised JSON form."""
    if not isinstance(data, dict):
        raise ConfigError(["the document must be a JSON object"])
    problems = ["$: unknown key %r" % key for key in data if key not in TOP_KEYS]
    for name, allowed in (("models", MODEL_KEYS), ("options", [k for _, k, _ in OPTION_KEYS])):
        part = data.get(name)
        if isinstance(part, dict):
            problems += ["$.%s: unknown key %r" % (name, key) for key in part if key not in allowed]
    layers = data.get("layers")
    if isinstance(layers, dict):
        normal = {}
        for key, value in layers.items():
            name = key[7:] if key.startswith("layers/") else key
            if not ID_RE.match(name):
                problems.append("$.layers: %r is not a layer ID" % key)
            normal[name] = value
        data = dict(data, layers=normal)
    problems += validate_named(data, "rebuild-config")
    for key, value in (data.get("options") or {}).items() if isinstance(data.get("options"), dict) else []:
        if key in ("source", "target") and isinstance(value, str) and not value.strip():
            problems.append("$.options.%s must not be empty" % key)
    order = data.get("buildOrder")
    if isinstance(order, list):
        if not order:
            problems.append("$.buildOrder must not be empty")
        if len(set(order)) != len(order):
            problems.append("$.buildOrder contains an area twice")
    if problems:
        raise ConfigError(problems)
    return jsonio.order_keys(data, TOP_KEYS)


def load_json_file(path: Path) -> Dict[str, Any]:
    try:
        data = json.loads(read_text_lf(path))
    except OSError as exc:
        raise ConfigError(["cannot read %s: %s" % (path, exc)], "usage")
    except ValueError as exc:
        raise ConfigError(["%s is not valid JSON: %s" % (path, exc)])
    return from_json(data)


# --- dict -> rebuild.md --------------------------------------------------------------------------------------------

def render_text(data: Dict[str, Any]) -> str:
    layers = data.get("layers") or {}
    width = max([len("layers/operations:")] + [len("layers/%s:" % name) for name in layers]) + 1
    layer_lines = "\n".join(("layers/%s:" % name).ljust(width) + value for name, value in layers.items())
    behavior = "behavior:".ljust(width) + "keep (always)"
    options = data["options"]
    models = data["models"]

    def yes(value: Any) -> str:
        return "yes" if value else "no"

    values = {"created": data.get("created") or "", "format_version": str(data.get("blueprintFormat", 1)),
              "source_version": data.get("sourceVersion") or "0.0.0", "layer_lines": layer_lines,
              "source": options["source"], "old_code": options["oldCode"], "target": options["target"],
              "pause_after_architect": yes(options["pauseAfterArchitect"]),
              "review_at_end": yes(options["reviewAtEnd"]), "shortcuts": options["shortcuts"],
              "inbox_override": yes(options["inboxOverride"]),
              "build_order": "\n".join("%d. %s" % (n, area) for n, area in enumerate(data["buildOrder"], 1))}
    for key in MODEL_KEYS:
        values["model_" + key] = models[key]
    text = render(read_text_lf(PLUGIN_ROOT / "templates" / "records" / "rebuild.md"), values)
    text = text.replace("behavior:          keep (always)", behavior, 1)
    return text if text.endswith("\n") else text + "\n"


def write(root: Path, data: Dict[str, Any]) -> str:
    """Write ``.amber/rebuild.md`` atomically from the JSON form. Returns the project-relative path."""
    atomic_write_text(config_path(root), render_text(data))
    return ".amber/rebuild.md"


def keep_layers(data: Dict[str, Any]) -> List[str]:
    return [name for name, value in (data.get("layers") or {}).items() if value == "keep"]


def tech_free(data: Dict[str, Any]) -> bool:
    return (data.get("layers") or {}).get("tech") == "free"


def semantic_problems(data: Dict[str, Any], area_ids: List[str], layer_ids: List[str]) -> List[str]:
    """Problems against a blueprint: unknown areas in the build order, unknown or missing layers."""
    problems = ["build order: unknown area %s" % area for area in data.get("buildOrder") or [] if area not in area_ids]
    layers = data.get("layers") or {}
    problems += ["layers: unknown layer %s" % name for name in layers if name not in layer_ids]
    problems += ["layers: layer %s has no keep/free choice" % name for name in layer_ids if name not in layers]
    return problems

