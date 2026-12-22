"""``decision new``, ``decision show`` and ``decision renumber`` (section 3.4, section 8.4)."""
from __future__ import annotations

from sdd_amber.platform import locking

import os
import re
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sdd_amber import PLUGIN_ROOT
from sdd_amber.blueprint import decisions as dec, index as index_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.blueprint.spec import DASH, RULE_ID_RE
from sdd_amber.init.templating import render
from sdd_amber.platform.fsio import atomic_write_text, read_text, read_text_lf

_ID_TOKEN = re.compile(r"(?<![A-Za-z0-9])D(\d{5,})(?![0-9])")


class DecisionError(Exception):
    def __init__(self, code: str, message: str, ref: Optional[str] = None) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.ref = ref


def _blueprint_markdown(bp: Blueprint):
    for current, dirs, files in os.walk(str(bp.amber)):
        dirs[:] = [d for d in dirs if d not in (".state", "archive")]
        for name in files:
            if name.endswith(".md"):
                yield Path(current) / name


def highest_decision_number(bp: Blueprint) -> int:
    """Highest decision number anywhere in the blueprint (file names and every Markdown mention)."""
    highest = 0
    for path in _blueprint_markdown(bp):
        for source in (path.name, read_text_lf(path)):
            for match in _ID_TOKEN.finditer(source):
                digits = match.group(1)
                if len(digits) > 5 and digits.startswith("0"):
                    continue  # not an ID the CLI can have written (format_id never pads beyond five digits)
                highest = max(highest, int(digits))
    return highest


def find_decisions(bp: Blueprint, decision_id: str) -> List[dec.Decision]:
    return [d for d in bp.decisions if d.effective_id == decision_id]


def _set_status_line(path: Path, status: str) -> None:
    text, newline = read_text(path)
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if line.startswith("- Status:"):
            lines[index] = "- Status: " + status
            break
    else:
        raise DecisionError("decision-format", "%s has no Status line" % path.name)
    atomic_write_text(path, "\n".join(lines), newline)


def _new_decision_unlocked(bp: Blueprint, area: Optional[str], title: str, origin: str = "ai", status: str = "accepted",
                 supersedes: Optional[List[str]] = None, rules: Optional[List[str]] = None,
                 today: Optional[str] = None) -> Tuple[Path, List[str]]:
    """Create a record. Returns ``(path, changed files relative to the project root)``."""
    title = " ".join(title.split())
    if not title:
        raise DecisionError("invalid-title", "the title must not be empty")
    if origin not in dec.ORIGIN_VALUES:
        raise DecisionError("invalid-origin", "--origin must be user or ai")
    if status not in dec.STATUS_VALUES:
        raise DecisionError("invalid-status", "--status must be accepted, shortcut or rejected")
    supersedes = supersedes or []
    rules = rules or []
    for rule_id in rules:
        if not RULE_ID_RE.fullmatch(rule_id):
            raise DecisionError("invalid-rule", "not a rule ID: %s" % rule_id, "rule:" + rule_id)
    lookup = bp.decision_map()
    for target in supersedes:
        found = lookup.get(target)
        if found is None:
            raise DecisionError("unknown-decision", "cannot supersede unknown decision %s" % target, "decision:" + target)
        if found.superseded_by:
            raise DecisionError("already-superseded", "%s is already %s" % (target, found.status), "decision:" + target)
    owner = bp.owner_of_rule(rules[0]) if rules else None
    if owner is None:
        owner = area
    if owner is None:
        raise DecisionError("area-required", "give --area (or a first rule that belongs to an area or layer)")
    folder = bp.folder_of(owner)
    if folder is None:
        raise DecisionError("unknown-area", "no area or layer named %r" % owner, "area:" + owner)
    number = highest_decision_number(bp) + 1
    new_id = dec.format_id(number)
    path = folder / "decisions" / ("%s-%s.md" % (new_id, dec.slugify(title)))
    template = read_text_lf(PLUGIN_ROOT / "templates" / "records" / "decision.md")
    text = render(template, {
        "id": new_id, "title": title, "status": status, "date": today or date.today().isoformat(), "origin": origin,
        "supersedes": ", ".join(supersedes) if supersedes else DASH, "rules": ", ".join(rules) if rules else DASH})
    atomic_write_text(path, text)
    changed = [bp.rel(path)]
    for target in supersedes:
        _set_status_line(lookup[target].path, "superseded by " + new_id)
        changed.append(bp.rel(lookup[target].path))
    changed += index_mod.regenerate(Blueprint(bp.root))
    return path, sorted(set(changed))


def _replace_id(text: str, old: str, new: str) -> str:
    return re.sub(r"(?<![A-Za-z0-9])%s(?![0-9])" % re.escape(old), new, text)


def renumber(bp: Blueprint, old_id: str, only_path: Optional[Path] = None) -> Tuple[str, List[str], List[str]]:
    """Give an unreleased record the next free ID. Returns ``(new id, changed files, files to review)``.

    With duplicate IDs ``only_path`` selects the record; references elsewhere stay and are returned as files to review.
    """
    records = find_decisions(bp, old_id)
    if not records:
        raise DecisionError("unknown-decision", "no decision record %s" % old_id, "decision:" + old_id)
    if len(records) > 1:
        if only_path is None:
            raise DecisionError("ambiguous-decision", "%s is used by %d records; pass --path <file> to choose: %s" % (
                old_id, len(records), ", ".join(bp.rel(r.path) for r in records)), "decision:" + old_id)
        chosen = [r for r in records if r.path.resolve() == Path(only_path).resolve()]
        if not chosen:
            raise DecisionError("unknown-decision", "%s is not a record named %s" % (only_path, old_id))
        record = chosen[0]
    else:
        record = records[0]
    if record.version != "unreleased":
        raise DecisionError("released-decision", "%s is released (Version: %s); only unreleased records can be "
                            "renumbered" % (old_id, record.version), "decision:" + old_id)
    new_id = dec.format_id(highest_decision_number(bp) + 1)
    duplicates = len(records) > 1
    changed = []  # type: List[str]
    review = []   # type: List[str]
    new_name = record.path.name.replace(old_id, new_id, 1)
    new_path = record.path.with_name(new_name)
    for path in _blueprint_markdown(bp):
        if path.name == "index.md" and path.parent.name == "decisions":
            continue
        text, newline = read_text(path)
        if path.resolve() == record.path.resolve():
            atomic_write_text(new_path, _replace_id(text, old_id, new_id), newline)
            if new_path != record.path:
                os.unlink(str(record.path))
            changed.append(bp.rel(new_path))
            continue
        if _ID_TOKEN.search(text) and re.search(r"(?<![A-Za-z0-9])%s(?![0-9])" % re.escape(old_id), text):
            if duplicates:
                review.append(bp.rel(path))
                continue
            atomic_write_text(path, _replace_id(text, old_id, new_id), newline)
            changed.append(bp.rel(path))
    changed += index_mod.regenerate(Blueprint(bp.root))
    return new_id, sorted(set(changed)), sorted(review)


def new_decision(bp: Blueprint, area: Optional[str], title: str, origin: str = "ai", status: str = "accepted",
                 supersedes: Optional[List[str]] = None, rules: Optional[List[str]] = None,
                 today: Optional[str] = None) -> Tuple[Path, List[str]]:
    """Create a record under the blueprint write lock (the next free ID is taken and written atomically, D00119).
    Returns ``(path, changed files relative to the project root)``."""
    with locking.hold(bp.root):
        return _new_decision_unlocked(bp, area, title, origin, status, supersedes, rules, today)
