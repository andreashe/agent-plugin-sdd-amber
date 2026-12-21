"""Golden cases ``behavior/<area>/examples/<case>/case.json`` (section 3.5)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List, Tuple

from sdd_amber.machine.validator import validate_named
from sdd_amber.platform.fsio import read_text_lf


def check_case(case_dir: Path) -> List[str]:
    """Problems of one golden case folder: invalid ``case.json`` or named files that do not exist."""
    case_file = Path(case_dir) / "case.json"
    if not case_file.is_file():
        return ["case.json is missing"]
    try:
        data = json.loads(read_text_lf(case_file))
    except ValueError as exc:
        return ["case.json is not valid JSON: %s" % exc]
    if not isinstance(data, dict):
        return ["case.json must contain a JSON object"]
    problems = ["case.json: " + message for message in validate_named(data, "case")]
    for key in ("input", "expected"):
        value = data.get(key)
        if not isinstance(value, str):
            continue
        parts = value.replace("\\", "/").split("/")
        if value.startswith(("/", "\\")) or (len(value) > 1 and value[1] == ":") or ".." in parts:
            problems.append("%s must be a file inside the case folder: %s" % (key, value))
        elif not (Path(case_dir) / value).is_file():
            problems.append("%s file does not exist: %s" % (key, value))
    if isinstance(data.get("input"), str) and data.get("input") == data.get("expected"):
        problems.append("input and expected name the same file")
    return problems


def unknown_rules(case_dir: Path, known: Iterable[str]) -> List[str]:
    """Rule IDs named by ``case.json`` that do not exist in the blueprint (a warning: the rule may still be written)."""
    try:
        data = json.loads(read_text_lf(Path(case_dir) / "case.json"))
    except (OSError, ValueError):
        return []
    rules = data.get("rules") if isinstance(data, dict) else None
    known = set(known)
    return [rule for rule in rules if isinstance(rule, str) and rule not in known] if isinstance(rules, list) else []


def case_dirs(behavior_dir: Path) -> List[Tuple[str, str, Path]]:
    """``[(area, case name, folder)]`` of every folder under ``behavior/<area>/examples/``."""
    found = []
    if not Path(behavior_dir).is_dir():
        return found
    for area in sorted(Path(behavior_dir).iterdir()):
        examples = area / "examples"
        if area.is_dir() and examples.is_dir():
            for case in sorted(examples.iterdir()):
                if case.is_dir():
                    found.append((area.name, case.name, case))
    return found
