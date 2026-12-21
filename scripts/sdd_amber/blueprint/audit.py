"""Audit event files (``.amber/audit/E<nnnnn>-<kind>-<title>.md``, section 3.14): the parser and the status
rule of a feature. Creating events, the audit index and the computed status live in ``sdd_amber.audit``."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sdd_amber.blueprint import mdtable
from sdd_amber.blueprint.spec import DASH, DECISION_RE, RULE_ID_RE, Problem
from sdd_amber.platform.fsio import read_text_lf

KINDS = ("feature", "feature-change", "baseline", "architecture", "rebuild")
HEADER_KEYS = ["Kind", "Date", "Source", "Areas", "Rules", "Decisions", "Comparison", "Relates to"]
FILE_RE = re.compile(r"^(E\d{5,})-(feature-change|feature|baseline|architecture|rebuild)-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")
HEADING_RE = re.compile(r"^# (E\d{5,}) [\u2013-] (.+)$")
EVENT_ID_RE = re.compile(r"E\d{5,}")
COMPARISON_RE = re.compile(r"A\d{5,}")
SECTIONS = {
    "feature": ["Summary", "Business reason", "Requirements", "Readiness", "Derived rules", "Assumptions"],
    "feature-change": ["Summary", "Business reason", "Requirements", "Readiness", "Derived rules", "Assumptions"],
    "baseline": ["Summary", "Derived rules"],
    "architecture": ["Question", "Result", "Why"],
    "rebuild": ["Summary", "Layer choices", "Models", "Verification"],
}


class EventRequirement:
    """One row of the ``Requirements`` table of an event (section 3.14.1)."""

    def __init__(self) -> None:
        self.id = ""
        self.text = ""
        self.reason = None            # type: Optional[str]   ``None``: the feature's business reason applies
        self.source_file = None       # type: Optional[str]   note file name when several notes exist
        self.lines = []               # type: List[int]       empty for ``prompt``
        self.note = ""                # text in parentheses after the lines, e.g. ``merged duplicate``
        self.rules = []               # type: List[str]
        self.covered = []             # type: List[str]       rules marked ``already covered``
        self.out_of_scope = False
        self.line = 0                 # 1-based line of the table row in the event file


_BASIS_SUFFIX = re.compile(r"\s*\((?:stated|derived|not stated)(?:,[^)]*)?\)\s*$")
_FROM_RE = re.compile(r"^(?:(?P<file>\S+?)\s+)?lines?\s+(?P<nums>\d[\d,\s\u2013-]*)(?P<rest>.*)$")


def strip_basis(text: str) -> str:
    """Remove a trailing ``(stated, line 5)``, ``(derived)`` or ``(not stated)`` marker."""
    return _BASIS_SUFFIX.sub("", text).strip()


def parse_line_numbers(text: str) -> List[int]:
    """``1\u20132, 5`` -> ``[1, 2, 5]``."""
    numbers = []  # type: List[int]
    for part in text.split(","):
        part = part.strip()
        found = re.match(r"^(\d+)\s*[\u2013-]\s*(\d+)$", part)
        if found and int(found.group(2)) - int(found.group(1)) < 10000:
            numbers += list(range(int(found.group(1)), int(found.group(2)) + 1))
        elif part.isdigit():
            numbers.append(int(part))
    return numbers


def parse_requirement(cells: List[str], line: int) -> EventRequirement:
    item = EventRequirement()
    item.line = line
    cells = cells + [""] * (5 - len(cells))
    item.id, item.text = cells[0], cells[1].replace("\\|", "|")
    reason = cells[2].replace("\\|", "|").strip()
    if reason.lower().startswith("see business reason") or reason.startswith(DASH) or not reason:
        item.reason = None
    else:
        item.reason = strip_basis(reason)
    found = _FROM_RE.match(cells[3].strip())
    if found:
        item.source_file = found.group("file")
        item.lines = parse_line_numbers(found.group("nums"))
        rest = found.group("rest").strip()
        item.note = rest[1:-1].strip() if rest.startswith("(") and rest.endswith(")") else rest
    rules_cell = cells[4].strip()
    if "out of scope" in rules_cell.lower():
        item.out_of_scope = True
    for part in rules_cell.split(","):
        ids = RULE_ID_RE.findall(part)
        item.rules += ids
        if "already covered" in part.lower():
            item.covered += ids
    return item


class Event:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.id = ""
        self.file_id = ""
        self.file_kind = ""
        self.title = ""
        self.header = {}          # type: Dict[str, str]
        self.header_keys = []     # type: List[str]
        self.kind = ""
        self.date = ""
        self.source = ""
        self.areas = []           # type: List[str]
        self.rules = []           # type: List[str]
        self.decisions = []       # type: List[str]
        self.comparison = None    # type: Optional[str]
        self.relates = []         # type: List[str]
        self.sections = []        # type: List[str]
        self.requirements = []    # type: List[List[str]]
        self.reqs = []            # type: List[EventRequirement]
        self.bodies = {}          # type: Dict[str, str]   section name -> text of the section
        self.derived = {}         # type: Dict[str, str]   rule ID -> text when recorded
        self.problems = []        # type: List[Problem]

    @property
    def effective_id(self) -> str:
        return self.id or self.file_id


def _list_cell(value: str, pattern: "re.Pattern[str]") -> List[str]:
    return [] if value in ("", DASH) else pattern.findall(value)


def parse_event_text(text: str, path: Path) -> Event:
    event = Event(path)
    match = FILE_RE.match(path.name)
    if match:
        event.file_id, event.file_kind = match.group(1), match.group(2)
    else:
        event.problems.append(Problem("event-file-name",
                                      "file name must be E<nnnnn>-<kind>-<short-title>.md, found %s" % path.name, 1))
        loose = re.match(r"^(E\d{5,})", path.name)
        event.file_id = loose.group(1) if loose else ""
    lines = text.split("\n")
    heading = HEADING_RE.match(lines[0]) if lines else None
    if heading:
        event.id, event.title = heading.group(1), heading.group(2).strip()
    else:
        event.problems.append(Problem("event-heading", "first line must be '# E<nnnnn> \u2013 <title>'", 1))
    index = 1
    while index < len(lines) and not lines[index].startswith("## "):
        field = re.match(r"^- ([A-Za-z ]+): ?(.*)$", lines[index])
        if field:
            event.header_keys.append(field.group(1))
            event.header[field.group(1)] = field.group(2).strip()
        index += 1
    if event.header_keys != HEADER_KEYS:
        event.problems.append(Problem("event-header", "header keys must be exactly %s in this order" % (
            ", ".join(HEADER_KEYS)), 1))
    event.kind = event.header.get("Kind", "")
    if event.kind not in KINDS:
        event.problems.append(Problem("event-kind", "invalid Kind %r" % event.kind, 1))
    elif event.file_kind and event.kind != event.file_kind:
        event.problems.append(Problem("event-kind", "Kind %r does not match the file name" % event.kind, 1))
    event.date = event.header.get("Date", "")
    event.source = event.header.get("Source", "")
    areas = event.header.get("Areas", "")
    event.areas = [] if areas in ("", DASH) else [a.strip() for a in areas.split(",") if a.strip()]
    event.rules = _list_cell(event.header.get("Rules", ""), RULE_ID_RE)
    event.decisions = _list_cell(event.header.get("Decisions", ""), DECISION_RE)
    comparison = event.header.get("Comparison", DASH)
    found = COMPARISON_RE.search(comparison) if comparison not in ("", DASH) else None
    event.comparison = found.group(0) if found else None
    event.relates = _list_cell(event.header.get("Relates to", ""), EVENT_ID_RE)
    event.sections = [line[3:].strip() for line in lines if line.startswith("## ")]
    expected = SECTIONS.get(event.kind)
    if expected and event.sections[:len(expected)] != expected:
        event.problems.append(Problem("event-sections", "sections of a %s event must be %s" % (
            event.kind, ", ".join(expected)), None))
    for position, line in enumerate(lines):
        if line.strip() == "## Requirements":
            found_table = mdtable.find_table(lines, position + 1, len(lines))
            if found_table:
                event.requirements = [cells for _, cells in found_table[2]]
                event.reqs = [parse_requirement(cells, number + 1) for number, cells in found_table[2]]
    _fill_bodies(event, lines)
    return event


def _fill_bodies(event: Event, lines: List[str]) -> None:
    name = None  # type: Optional[str]
    chunk = []  # type: List[str]
    sections = []  # type: List[Tuple[str, List[str]]]
    for line in lines:
        if line.startswith("## "):
            if name is not None:
                sections.append((name, chunk))
            name, chunk = line[3:].strip(), []
        elif name is not None:
            chunk.append(line)
    if name is not None:
        sections.append((name, chunk))
    for section, body in sections:
        event.bodies[section] = "\n".join(body).strip()
        if section == "Derived rules":
            found = mdtable.find_table(body, 0, len(body))
            if found:
                for _, cells in found[2]:
                    if len(cells) >= 2:
                        event.derived[cells[0]] = mdtable.unescape(cells[1])


def parse_event(path: Path) -> Event:
    return parse_event_text(read_text_lf(path), Path(path))


def feature_status(rule_status: List[str]) -> str:
    """Status of a feature from the current statuses of its rule set (section 3.14.1).

    ``dropped`` when every rule is removed; otherwise computed over the non-removed rules:
    ``done`` / ``done-with-shortcuts`` (all implemented or shortcut), ``partial`` (some), ``planned`` (none).
    EXTENSION (B05): replaced rules are followed through decisions, requirements and ``covered`` are honoured.
    """
    if not rule_status:
        return "planned"
    live = [status for status in rule_status if status != "removed"]
    if not live:
        return "dropped"
    built = [status for status in live if status in ("implemented", "shortcut")]
    if len(built) == len(live):
        return "done-with-shortcuts" if "shortcut" in live else "done"
    return "partial" if built else "planned"
