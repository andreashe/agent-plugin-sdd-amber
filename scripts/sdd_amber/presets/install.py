"""``presets install``: the file part of installing a preset (section 5.2).

Empty layer: the preset's ``spec.md`` is written, a decision record "Adopted from preset <name> v<version>" is created,
the preset is recorded in ``installedPresets`` and ``amberJson`` is merged (top-level keys). A filled layer, another
installed version or a related variant never gets overwritten or merged: a conflict file is written to the inbox.
Setup commands and file copies are only planned unless ``run_setup`` is set (the skill does that after confirmation);
an existing project file is never overwritten.
"""
from __future__ import annotations

import copy
import os
import re
import shutil
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from sdd_amber import PLUGIN_ROOT
from sdd_amber.blueprint import config as cfg, spec as spec_mod
from sdd_amber.blueprint.decision_ops import DecisionError, new_decision
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.init import create, detect as detect_mod, testsetup
from sdd_amber.init.templating import render
from sdd_amber.platform import trust as trust_mod
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf
from sdd_amber.platform.procs import RunResult, run_command
from sdd_amber.presets import sources
from sdd_amber.presets.sources import Preset

PROTECTED_KEYS = ("formatVersion", "installedPresets", "counters")
TOOLS_HEADING = "Current tools (replaceable)"


class PresetError(Exception):
    def __init__(self, code: str, message: str, ref: Optional[str] = None) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.ref = ref


def _normal(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().rstrip(".")).casefold()


def section_text(text: str, heading: str) -> str:
    """The body of a ``## heading`` section of a spec."""
    match = re.search(r"(?m)^## %s\s*\n(.*?)(?=^## |\Z)" % re.escape(heading), text, re.DOTALL)
    return match.group(1).strip() if match else ""


def layer_is_empty(bp: Blueprint, layer: str) -> bool:
    """Is the layer's ``spec.md`` identical to the template (with the layer's own title, purpose and scope)?"""
    spec = bp.specs.get(layer)
    path = bp.layers_dir / layer / "spec.md"
    if spec is None or not path.is_file():
        return False
    template = read_text_lf(create.RECORDS / "spec-layer.md")
    expected = render(template, {"id": layer, "title": spec.title, "purpose": spec.purpose,
                                 "out_of_scope": section_text(read_text_lf(path), "Out of scope")})
    return _normal(expected) == _normal(read_text_lf(path)) or (
        not spec.rules and not spec.fixed and not spec.rationale and section_text(read_text_lf(path), TOOLS_HEADING)
        == section_text(template, TOOLS_HEADING) and section_text(read_text_lf(path), "Open points") == "None.")


def _related(bp: Blueprint, preset: Preset, installed: Dict[str, Any], env: Optional[Dict[str, str]]) -> List[str]:
    """Reasons from installed presets that are the base of this preset, variants of it or of the same base."""
    reasons = []  # type: List[str]
    for other, entry in sorted(installed.items()):
        if other == preset.name or not isinstance(entry, dict):
            continue
        found = sources.find_preset(bp.root, bp.config, other, env)
        other_base = found.variant_of if found and not found.error else None
        if preset.variant_of == other:
            reasons.append("its base preset %s v%s is installed" % (other, entry.get("version")))
        elif other_base == preset.name:
            reasons.append("its variant %s v%s is installed" % (other, entry.get("version")))
        elif preset.variant_of and other_base == preset.variant_of:
            reasons.append("another variant, %s v%s, is installed" % (other, entry.get("version")))
    return reasons


def _rule_rows(text: str, layer: str) -> List[Dict[str, str]]:
    parsed = spec_mod.parse_spec_text(text, Path("spec.md"), "layer", layer)
    return [{"id": e.id, "text": e.text, "status": e.status} for e in parsed.rules if e.status != "removed"]


def _differences(layer_text: str, preset_text: str, layer: str) -> Dict[str, List[str]]:
    mine = _rule_rows(layer_text, layer)
    theirs = _rule_rows(preset_text, layer)
    mine_set = {_normal(r["text"]) for r in mine}
    theirs_set = {_normal(r["text"]) for r in theirs}
    return {"onlyInPreset": [r["text"] for r in theirs if _normal(r["text"]) not in mine_set],
            "onlyInLayer": [r["text"] for r in mine if _normal(r["text"]) not in theirs_set],
            "inBoth": [r["text"] for r in theirs if _normal(r["text"]) in mine_set]}


def _header(source: str, kind: str, areas: List[str], day: str) -> str:
    return "---\nsource: %s\ndate: %s\nkind: %s\nareas: %s\n---\n\n" % (source, day, kind, ", ".join(areas))


def conflict_text(preset: Preset, layer: str, reasons: List[str], layer_text: str, preset_text: str, day: str) -> str:
    diff = _differences(layer_text, preset_text, layer)
    out = [_header("presets", "question", [layer], day),
           "# Preset `%s` v%s does not fit layer `%s`\n" % (preset.name, preset.version, layer),
           "The plugin never overwrites or merges a layer that already has content. Why this is a conflict:\n"]
    out += ["- %s" % reason for reason in reasons]
    out += ["", "## Differences", "",
            "Rules only in the preset (%d):" % len(diff["onlyInPreset"])]
    out += ["- %s" % text for text in diff["onlyInPreset"]] or ["- none"]
    out += ["", "Rules only in the layer (%d):" % len(diff["onlyInLayer"])]
    out += ["- %s" % text for text in diff["onlyInLayer"]] or ["- none"]
    out += ["", "Rules in both (%d):" % len(diff["inBoth"])]
    out += ["- %s" % text for text in diff["inBoth"]] or ["- none"]
    out += ["", "## To decide", "",
            "Keep the layer as it is, or adopt single rules of the preset by hand (`resolve` can turn this note into "
            "questions). Preset: `%s`." % preset.path.as_posix(), ""]
    return "\n".join(out)


def _language_choice(preset: Preset, detected: List[str]) -> List[str]:
    chosen = [lang for lang in detected if lang in preset.language_setups]
    if "typescript" in chosen and "javascript" in chosen:
        chosen.remove("javascript")
    return chosen


def _merge_amber_json(base: Dict[str, Any], extra: Dict[str, Any]) -> Dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in extra.items():
        if isinstance(value, list) and isinstance(merged.get(key), list):
            merged[key] = merged[key] + copy.deepcopy(value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def file_plan(preset: Preset, root: Path) -> List[Dict[str, str]]:
    """Files of ``files/`` that would be copied; an existing project file is reported and skipped."""
    plan = []  # type: List[Dict[str, str]]
    if not preset.files_dir.is_dir():
        return plan
    for current, dirs, names in os.walk(str(preset.files_dir)):
        dirs.sort()
        for name in sorted(names):
            source = Path(current) / name
            rel = os.path.relpath(str(source), str(preset.files_dir)).replace(os.sep, "/")
            exists = (Path(root) / rel).exists()
            plan.append({"from": str(source), "to": rel, "status": "skip-exists" if exists else "copy"})
    return plan


def _tools_text(chosen: List[str], preset: Preset) -> str:
    lines = []
    for lang in chosen:
        tools = preset.language_setups[lang].get("tools")
        lines.append("- %s: %s" % (lang, tools if isinstance(tools, str) and tools else "see setup.%s.json" % lang))
    return "\n".join(lines)


def _set_section(text: str, heading: str, body: str) -> str:
    pattern = re.compile(r"(?m)^(## %s\s*\n)(.*?)(?=^## |\Z)" % re.escape(heading), re.DOTALL)
    if not pattern.search(text):
        return text
    return pattern.sub(lambda m: m.group(1) + body.strip() + "\n\n", text, count=1)


def _known_languages(root: Path) -> List[str]:
    """Languages found in the project files; when there are none yet, the language named in ``layers/tech``."""
    languages = list(detect_mod.detect(root)["languages"])
    if not languages:
        named = testsetup.language_from_tech_layer(root)
        if named:
            languages.append(named)
    return languages


# Settings that only work once the setup commands ran (the tool is installed). They are kept back in the registry
# entry (``deferred``) until ``implement`` ran the setup in its ``tools`` step (D00118).
DEFERRED_UNTIL_SETUP = ("lintOnEdit",)


def _steps_and_settings(preset: Preset, chosen: List[str]) -> Any:
    steps = list(preset.setup)
    amber_extra = copy.deepcopy(preset.amber_json)
    for lang in chosen:
        body = preset.language_setups[lang]
        steps += [s for s in body.get("setup", []) if isinstance(s, dict)]
        if isinstance(body.get("amberJson"), dict):
            amber_extra = _merge_amber_json(amber_extra, body["amberJson"])
    for key in [k for k in amber_extra if k in PROTECTED_KEYS]:
        del amber_extra[key]
    return steps, amber_extra


def _plain_steps(steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [{"description": str(s.get("description", "")), "command": [str(c) for c in s.get("command") or []]}
            for s in steps]


def _defer(amber_extra: Dict[str, Any], steps: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Take the settings out of ``amber_extra`` that need the setup to have run; returns them."""
    if not steps:
        return {}
    return {key: amber_extra.pop(key) for key in DEFERRED_UNTIL_SETUP if key in amber_extra}


def needs_completion(bp: Blueprint, preset: Preset, entry: Optional[Dict[str, Any]]) -> bool:
    """A language preset whose tools were never chosen: installed before any language was known (D00118)."""
    if not preset.language_setups or not isinstance(entry, dict) or entry.get("languages"):
        return False
    text = read_text_lf(bp.layers_dir / preset.layer / "spec.md")
    if section_text(text, TOOLS_HEADING).strip() == "None chosen yet.":
        return True
    # tools text written by someone else, but none of the preset's command settings is in amber.json yet
    keys = set(preset.amber_json)
    for body in preset.language_setups.values():
        keys.update(body.get("amberJson") or {})
    return not any(bp.config.get(key) not in (None, [], {}, "", False) for key in keys)


def _complete_languages(bp: Blueprint, preset: Preset, config: Dict[str, Any], result: Dict[str, Any],
                        dry_run: bool, day: str) -> bool:
    """A language preset installed before any language was known gets its tools as soon as a language is known
    (project files or ``layers/tech``). No question is asked. The setup commands are not run here: they wait in the
    registry entry (``setupPending``) for the ``tools`` step of ``implement``, and so do the settings that need them
    (``deferred``, e.g. ``lintOnEdit``). Returns True when it did something."""
    registry = config.get("installedPresets") if isinstance(config.get("installedPresets"), dict) else {}
    entry = registry.get(preset.name)
    if not needs_completion(bp, preset, entry):
        return False
    chosen = _language_choice(preset, _known_languages(bp.root))
    if not chosen:
        result["noLanguage"] = True
        return False
    steps, amber_extra = _steps_and_settings(preset, chosen)
    deferred = _defer(amber_extra, steps)
    result.update({"action": "completed", "languages": chosen, "noLanguage": False,
                   "reason": "tools chosen for %s now that the language is known" % ", ".join(chosen),
                   "setup": _plain_steps(steps), "amberJson": {"apply": amber_extra, "replaced": []},
                   "trustRequired": any(key in trust_mod.COMMAND_KEYS for key in amber_extra), "files": []})
    if dry_run:
        return True
    layer_path = bp.layers_dir / preset.layer / "spec.md"
    text = read_text_lf(layer_path)
    if section_text(text, TOOLS_HEADING).strip() == "None chosen yet.":
        atomic_write_text(layer_path, _set_section(text, TOOLS_HEADING, _tools_text(chosen, preset)))
        result["changed"].append(bp.rel(layer_path))
    try:
        decision_path, decision_changed = new_decision(
            bp, preset.layer, "Tools chosen for preset `%s`: %s" % (preset.name, ", ".join(chosen)), origin="ai",
            rules=[], today=day)
    except DecisionError as exc:
        raise PresetError(exc.code, exc.message, exc.ref)
    result["decision"] = decision_path.name.split("-", 1)[0]
    result["changed"] += [p for p in decision_changed if p not in result["changed"]]
    fresh = Blueprint(bp.root)
    was_trusted = trust_mod.is_trusted(bp.root, fresh.config) or not trust_mod.has_commands(fresh.config)
    new_config = dict(fresh.config)
    new_config.update(amber_extra)
    registry = dict(new_config.get("installedPresets") or {})
    item = dict(registry.get(preset.name) or {})
    item["languages"] = chosen
    if steps:
        item["setupPending"] = _plain_steps(steps)
    if deferred:
        item["deferred"] = deferred
    registry[preset.name] = item
    new_config["installedPresets"] = registry
    cfg.write_config(bp.root, new_config)
    result["changed"].append(".amber/amber.json")
    if was_trusted and result["trustRequired"]:
        # the commands come from a built-in or configured preset the project already adopted (D00118)
        trust_mod.store_trust(bp.root, new_config)
        result["changed"].append(".amber/.state/trust.json")
    return True


def complete_pending(bp: Blueprint, today: Optional[str] = None, env: Optional[Dict[str, str]] = None
                     ) -> List[Dict[str, Any]]:
    """Complete every installed language preset whose tools were never chosen (``implement start``, D00118).
    Returns the ``completed`` results; never raises for a preset that cannot be found."""
    done = []  # type: List[Dict[str, Any]]
    registry = bp.config.get("installedPresets") if isinstance(bp.config.get("installedPresets"), dict) else {}
    for name in sorted(registry):
        preset = sources.find_preset(bp.root, bp.config, name, env)
        if preset is None or preset.error:
            continue
        result = {"name": name, "changed": [], "noLanguage": False}  # type: Dict[str, Any]
        try:
            if _complete_languages(bp, preset, bp.config, result, False, today or date.today().isoformat()):
                done.append(result)
                bp = Blueprint(bp.root)
        except PresetError:
            continue
    return done


def pending_setup(config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """``[{"preset", "setup": [...], "deferred": {...}}]`` of installed presets whose setup has not run yet."""
    registry = config.get("installedPresets") if isinstance(config.get("installedPresets"), dict) else {}
    found = []
    for name in sorted(registry):
        item = registry[name] if isinstance(registry[name], dict) else {}
        if item.get("setupPending"):
            found.append({"preset": name, "setup": list(item["setupPending"]),
                          "deferred": dict(item.get("deferred") or {})})
    return found


def setup_done(root: Path) -> List[str]:
    """The ``tools`` step passed: apply the deferred settings, clear ``setupPending``. Returns the changed files."""
    from sdd_amber.platform import locking
    with locking.hold(root):
        config, _ = cfg.read_config(root)
        if config is None:
            return []
        was_trusted = trust_mod.is_trusted(root, config) or not trust_mod.has_commands(config)
        registry = dict(config.get("installedPresets") or {})
        changed = False
        for name, item in list(registry.items()):
            if isinstance(item, dict) and (item.get("setupPending") or item.get("deferred")):
                item = dict(item)
                config.update(item.pop("deferred", None) or {})
                item.pop("setupPending", None)
                registry[name] = item
                changed = True
        if not changed:
            return []
        config["installedPresets"] = registry
        cfg.write_config(root, config)
        out = [".amber/amber.json"]
        if was_trusted:
            trust_mod.store_trust(root, config)
            out.append(".amber/.state/trust.json")
        return out


def install(bp: Blueprint, name: str, dry_run: bool = False, run_setup: bool = False,
            env: Optional[Dict[str, str]] = None, runner: Callable[..., RunResult] = run_command,
            today: Optional[str] = None) -> Dict[str, Any]:
    """Install (or plan) one preset. Returns the ``presets-install`` document body (see its schema)."""
    root = bp.root
    day = today or date.today().isoformat()
    preset = sources.find_preset(root, bp.config, name, env)
    if preset is None:
        raise PresetError("preset-not-found", "no preset named %r in any source (try: sdd-amber presets list)" % name,
                          "file:" + name)
    if preset.error:
        raise PresetError("preset-invalid", "preset %s is invalid: %s" % (preset.name, preset.error))
    layer = preset.layer
    if layer not in bp.specs or layer not in bp.layer_folders:
        raise PresetError("layer-missing", "the preset targets the layer %r, which this blueprint does not have "
                          "(sdd-amber layer add %s)" % (layer, layer), "layer:" + layer)
    config = bp.config
    installed = config.get("installedPresets") if isinstance(config.get("installedPresets"), dict) else {}
    result = {"name": preset.name, "version": preset.version, "layer": layer, "source": preset.source,
              "dryRun": dry_run, "action": "installed", "reason": None, "reasons": [], "decision": None,
              "specWritten": False, "conflictFile": None, "conflictCreated": False, "amberJson": {"apply": {}, "replaced": []},
              "trustRequired": False, "languages": [], "noLanguage": False, "setup": [], "files": [], "setupRun": [],
              "changed": []}  # type: Dict[str, Any]
    current = installed.get(preset.name) if isinstance(installed.get(preset.name), dict) else None
    if current is not None and current.get("version") == preset.version:
        completed = _complete_languages(bp, preset, config, result, dry_run, day)
        if completed:
            return result
        result["action"] = "unchanged"
        result["reason"] = "preset %s v%s is already installed" % (preset.name, preset.version)
        return result
    layer_path = bp.layers_dir / layer / "spec.md"
    layer_text = read_text_lf(layer_path)
    preset_text = read_text_lf(preset.spec_path)
    reasons = []  # type: List[str]
    if current is not None:
        reasons.append("version %s of %s is installed, this is version %s" % (current.get("version"), preset.name,
                                                                              preset.version))
    reasons += ["a related preset is installed: " + r for r in _related(bp, preset, installed, env)]
    if not layer_is_empty(bp, layer):
        reasons.append("layer %s already has content" % layer)
    if reasons:
        path = bp.inbox_dir / ("preset-%s-conflict.md" % preset.name)
        result["action"], result["reasons"], result["reason"] = "conflict", reasons, "; ".join(reasons)
        result["conflictFile"] = bp.rel(path)
        if not path.exists():
            result["conflictCreated"] = True
            if not dry_run:
                atomic_write_text(path, conflict_text(preset, layer, reasons, layer_text, preset_text, day))
                result["changed"].append(bp.rel(path))
        return result
    parsed = spec_mod.parse_spec_text(preset_text, preset.spec_path, "layer", layer)
    if parsed.marker_kind != "layer" or parsed.marker_id != layer:
        raise PresetError("preset-invalid", "spec.md of preset %s must carry <!-- amber:layer id=%s -->" % (
            preset.name, layer))
    foreign = [e.id for e in parsed.entries if not e.id.startswith(layer + "-")]
    if foreign or parsed.problems:
        raise PresetError("preset-invalid", "spec.md of preset %s is not a valid layer spec (%s)" % (
            preset.name, ", ".join(foreign) or parsed.problems[0].message))
    chosen = _language_choice(preset, _known_languages(root))
    result["languages"] = chosen
    result["noLanguage"] = bool(preset.language_setups) and not chosen
    spec_text = preset_text
    if preset.language_setups:
        spec_text = _set_section(spec_text, TOOLS_HEADING, _tools_text(chosen, preset) if chosen else "None chosen yet.")
    steps, amber_extra = _steps_and_settings(preset, chosen)
    result["setup"] = _plain_steps(steps)
    deferred = {} if run_setup else _defer(amber_extra, steps)
    replaced = [{"key": key, "old": config[key], "new": value} for key, value in amber_extra.items()
                if key in config and config[key] != value and config[key] not in (None, [], {}, "")]
    result["amberJson"] = {"apply": amber_extra, "replaced": replaced}
    result["trustRequired"] = any(key in trust_mod.COMMAND_KEYS for key in amber_extra)
    result["files"] = file_plan(preset, root)
    result["noLanguageFile"] = None  # no question is written: tools are chosen once the language is known
    if dry_run:
        return result
    # --- write -------------------------------------------------------------------------------------------------
    changed = result["changed"]
    atomic_write_text(layer_path, spec_text)
    changed.append(bp.rel(layer_path))
    result["specWritten"] = True
    rule_ids = [e.id for e in parsed.rules if e.status != "removed"]
    try:
        decision_path, decision_changed = new_decision(
            bp, layer, "Adopted from preset `%s` v%s" % (preset.name, preset.version), origin="user", rules=rule_ids,
            today=day)
    except DecisionError as exc:
        raise PresetError(exc.code, exc.message, exc.ref)
    decision_id = decision_path.name.split("-", 1)[0]
    result["decision"] = decision_id
    changed += [p for p in decision_changed if p not in changed]
    written = spec_mod.parse_spec_text(read_text_lf(layer_path), layer_path, "layer", layer)
    edits = {entry.line: {5: decision_id} for entry in written.rules if entry.decision_cell.strip() in ("\u2014", "")}
    if edits:
        spec_mod.rewrite_rows(layer_path, edits)
    fresh = Blueprint(root)
    config = dict(fresh.config)
    config.update(amber_extra)
    registry = dict(config.get("installedPresets")) if isinstance(config.get("installedPresets"), dict) else {}
    entry = {"version": preset.version, "source": preset.source, "decision": decision_id}  # type: Dict[str, Any]
    if chosen:
        entry["languages"] = chosen
    if steps and not run_setup:
        entry["setupPending"] = _plain_steps(steps)  # implement runs them in its tools step (D00118)
    if deferred:
        entry["deferred"] = deferred
    registry[preset.name] = entry
    config["installedPresets"] = registry
    cfg.write_config(root, config)
    changed.append(".amber/amber.json")
    if run_setup:
        for item in result["files"]:
            if item["status"] == "copy":
                target = root / item["to"]
                if target.exists():
                    item["status"] = "skip-exists"
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(item["from"], str(target))
                item["status"] = "copied"
                changed.append(item["to"])
        for step in result["setup"]:
            outcome = runner(step["command"], cwd=str(root), timeout=30 * 60)
            result["setupRun"].append({"command": step["command"], "exitCode": outcome.exit_code, "ok": outcome.ok,
                                       "error": outcome.error, "stderr": outcome.stderr[-400:]})
    result["changed"] = sorted(set(changed))
    return result
