"""Loading and validating ``variant-<x>.json`` (section 6.2.2, "Variant format").

Checks: the JSON Schema ``templates/schemas/variant.schema.json``, then the semantic checks: the ID matches the
file name and ``architecture.maxVariants``; component and interface names are unique; interface providers and
dependency endpoints exist; ``via`` names an interface of the target; every component's layer is in ``layers``
(which must be unique); rule IDs exist; scenarios are exactly the scenarios of ``brief.md`` and touch existing
components; ``supersedes`` names non-superseded decisions of ``layers/tech``. A variant with a problem is
excluded (reason ``invalid``). Size and near-duplicates are warnings.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from sdd_amber.arch.brief import Brief
from sdd_amber.arch.state import read_json
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine.validator import validate_named
from sdd_amber.platform.fsio import read_text_lf

FILE_RE = re.compile(r"^variant-([a-z])\.json$")
LETTERS = "abc"
MAX_VARIANT_LINES = 150


class Variant:
    def __init__(self, letter: str, path: Path) -> None:
        self.id = letter
        self.path = path
        self.data = {}          # type: Dict[str, Any]
        self.problems = []      # type: List[str]
        self.warnings = []      # type: List[str]

    @property
    def title(self) -> str:
        return str(self.data.get("title", "")) if isinstance(self.data, dict) else ""

    @property
    def components(self) -> List[Dict[str, Any]]:
        return list(self.data.get("components") or [])

    @property
    def interfaces(self) -> List[Dict[str, Any]]:
        return list(self.data.get("interfaces") or [])

    @property
    def dependencies(self) -> List[Dict[str, Any]]:
        return list(self.data.get("dependencies") or [])

    def component_names(self) -> List[str]:
        return [c["name"] for c in self.components]

    def interface_names(self) -> List[str]:
        return [i["name"] for i in self.interfaces]

    def known_names(self) -> List[str]:
        """Names evidence may cite: components, interfaces, external dependencies and layers."""
        names = self.component_names() + self.interface_names()
        names += [e.get("name", "") for e in self.data.get("externalDependencies") or [] if isinstance(e, dict)]
        names += [str(layer) for layer in self.data.get("layers") or []]
        return [n for n in names if n]

    @property
    def supersedes(self) -> List[str]:
        value = self.data.get("supersedes") if isinstance(self.data, dict) else None
        return list(value) if isinstance(value, list) else []

    @property
    def valid(self) -> bool:
        return not self.problems


def variant_files(folder: Path) -> List[Path]:
    return sorted(p for p in folder.iterdir() if p.is_file() and FILE_RE.match(p.name)) if folder.is_dir() else []


def _duplicates(names: List[str]) -> List[str]:
    seen, twice = set(), []  # type: ignore[var-annotated]
    for name in names:
        if name in seen and name not in twice:
            twice.append(name)
        seen.add(name)
    return twice


def _semantic(bp: Blueprint, variant: Variant, brief: Brief) -> None:
    data = variant.data
    add = variant.problems.append
    if data.get("id") != variant.id:
        add("id %r does not match the file name %s" % (data.get("id"), variant.path.name))
    components = variant.component_names()
    interfaces = variant.interface_names()
    for name in _duplicates(components):
        add("component name %s is used twice" % name)
    for name in _duplicates(interfaces):
        add("interface name %s is used twice" % name)
    for name in sorted(set(components) & set(interfaces)):
        add("%s is both a component and an interface" % name)
    if not components:
        add("the variant has no components")
    layers = [str(layer) for layer in data.get("layers") or []]
    if not layers:
        add("layers is empty")
    for name in _duplicates(layers):
        add("layer %s is listed twice" % name)
    entries = bp.entry_map()
    for component in variant.components:
        if component["layer"] not in layers:
            add("component %s is in layer %s, which is not in layers" % (component["name"], component["layer"]))
        for rule_id in component["rules"]:
            if rule_id not in entries:
                add("component %s names unknown rule %s" % (component["name"], rule_id))
    providers = {}
    for interface in variant.interfaces:
        providers[interface["name"]] = interface["provider"]
        if interface["provider"] not in components:
            add("interface %s has provider %s, which is not a component" % (interface["name"], interface["provider"]))
    for number, dependency in enumerate(variant.dependencies, 1):
        for end in ("from", "to"):
            if dependency[end] not in components:
                add("dependency %d: %s %s is not a component" % (number, end, dependency[end]))
        via = dependency.get("via")
        if via:
            if via not in providers:
                add("dependency %d: via %s is not an interface" % (number, via))
            elif providers[via] != dependency["to"]:
                add("dependency %d: interface %s is provided by %s, not by %s" % (
                    number, via, providers[via], dependency["to"]))
        if dependency["from"] == dependency["to"]:
            add("dependency %d points from %s to itself" % (number, dependency["from"]))
    seen = []
    for scenario in data.get("scenarios") or []:
        sid = scenario["id"]
        if sid in seen:
            add("scenario %s is listed twice" % sid)
        seen.append(sid)
        if brief.scenarios and sid not in brief.scenarios:
            add("scenario %s is not a change scenario of brief.md" % sid)
        for name in scenario["touches"]:
            if name not in components:
                add("scenario %s touches %s, which is not a component" % (sid, name))
    for sid in brief.scenarios:
        if sid not in seen:
            add("scenario %s of brief.md is missing" % sid)
    supersedes = data.get("supersedes")
    if supersedes is not None:
        lookup = bp.decision_map()
        for decision_id in supersedes:
            found = lookup.get(decision_id)
            if found is None or found.owner != "tech":
                add("supersedes %s, which is not a decision of layers/tech" % decision_id)
            elif found.superseded_by:
                add("supersedes %s, which is already %s" % (decision_id, found.status))


def load(bp: Blueprint, folder: Path, brief: Brief, max_variants: int) -> List[Variant]:
    """All ``variant-<x>.json`` files of ``folder``, each with its problems and warnings."""
    found = []
    for path in variant_files(folder):
        letter = FILE_RE.match(path.name).group(1)  # type: ignore[union-attr]
        variant = Variant(letter, path)
        found.append(variant)
        if letter not in LETTERS[:max_variants]:
            variant.problems.append("variant %s exceeds architecture.maxVariants (%d)" % (letter, max_variants))
            continue
        data, error = read_json(path)
        if error:
            variant.problems.append(error)
            continue
        issues = validate_named(data, "variant")
        if issues:
            variant.problems.extend("schema: " + issue for issue in issues)
            variant.data = data if isinstance(data, dict) else {}
            continue
        variant.data = data
        _semantic(bp, variant, brief)
        content = len([line for line in read_text_lf(path).split("\n") if line.strip()])
        if content > MAX_VARIANT_LINES:
            variant.warnings.append("variant %s has %d lines of content; keep it to about %d" % (
                letter, content, MAX_VARIANT_LINES))
    _near_duplicates([v for v in found if v.valid])
    return found


def _shape(variant: Variant) -> Any:
    return (frozenset(variant.component_names()),
            frozenset((d["from"], d["to"]) for d in variant.dependencies))


def _near_duplicates(variants: List[Variant]) -> None:
    for index, first in enumerate(variants):
        for second in variants[index + 1:]:
            if _shape(first) == _shape(second):
                second.warnings.append("variant %s has the same components and dependencies as variant %s "
                                       "(near-duplicate)" % (second.id, first.id))


def by_id(variants: List[Variant]) -> Dict[str, Variant]:
    return {v.id: v for v in variants}


def find(variants: List[Variant], letter: str) -> Optional[Variant]:
    return by_id(variants).get(letter)
