"""``spec.md`` parser (areas and layers): rules, fixed requirements, rationale (section 3.3)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sdd_amber.blueprint import mdtable
from sdd_amber.platform.fsio import atomic_write_text, read_text, read_text_lf

RULE_COLS = ["ID", "Rule", "Status", "Since", "Verify", "Decision"]
FIXED_COLS = ["ID", "Requirement", "Status", "Since", "Verify", "Source"]
RATIONALE_COLS = ["Rules", "Reason", "Basis", "Origin"]
AREA_SECTIONS = ["Purpose", "Rules", "Fixed requirements", "Rationale", "Out of scope", "Open points"]
LAYER_SECTIONS = ["Purpose", "Rules", "Current tools (replaceable)", "Fixed requirements", "Rationale",
                  "Out of scope", "Open points"]
STATUSES = ("planned", "implemented", "shortcut", "removed")
VERIFY_VALUES = ("test", "review")
BASIS_VALUES = ("stated", "derived", "not stated")
DASH = "\u2014"
RULE_ID_RE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*-F?[1-9][0-9]*")
DECISION_RE = re.compile(r"D\d{5,}")
MARKER_RE = re.compile(r"<!--\s*amber:(area|layer)\s+id=([^\s>]+)\s*-->")


class Problem:
    """A structural problem found while parsing: ``code``, ``message`` and 1-based ``line``."""

    def __init__(self, code: str, message: str, line: Optional[int] = None) -> None:
        self.code = code
        self.message = message
        self.line = line

    def __repr__(self) -> str:
        return "Problem(%r, %r, %r)" % (self.code, self.message, self.line)


class Entry:
    """A rule (``<area>-<n>``) or fixed requirement (``<area>-F<n>``); ``line`` is 1-based."""

    def __init__(self, fixed: bool) -> None:
        self.fixed = fixed
        self.id = ""
        self.text = ""
        self.struck = False
        self.status = ""
        self.since = ""
        self.verify = ""
        self.decisions = []  # type: List[str]
        self.decision_cell = ""
        self.source = ""
        self.line = 0
        self.spec_id = ""

    @property
    def number(self) -> int:
        match = re.search(r"-F?(\d+)$", self.id)
        return int(match.group(1)) if match else 0


class RationaleEntry:
    def __init__(self) -> None:
        self.rules = []  # type: List[str]
        self.reason = ""
        self.basis = ""
        self.origin = ""
        self.line = 0
        self.struck = False
        self.spec_id = ""


class Spec:
    """Parsed ``spec.md`` of an area or layer."""

    def __init__(self, path: Path, kind: str, folder_id: str) -> None:
        self.path = path
        self.kind = kind            # "area" | "layer" (by folder)
        self.folder_id = folder_id
        self.marker_kind = None     # type: Optional[str]
        self.marker_id = None       # type: Optional[str]
        self.title = ""
        self.line_count = 0
        self.purpose = ""
        self.headings = []          # type: List[Tuple[str, int]]
        self.rules = []             # type: List[Entry]
        self.fixed = []             # type: List[Entry]
        self.rationale = []         # type: List[RationaleEntry]
        self.problems = []          # type: List[Problem]

    @property
    def entries(self) -> List[Entry]:
        return self.rules + self.fixed

    def section_names(self) -> List[str]:
        return [name for name, _ in self.headings]


def _decision_ids(cell: str) -> List[str]:
    return DECISION_RE.findall(cell)


def _parse_entries(spec: Spec, lines: List[str], bounds: Tuple[int, int], fixed: bool) -> List[Entry]:
    expected = FIXED_COLS if fixed else RULE_COLS
    found = mdtable.find_table(lines, bounds[0], bounds[1])
    if found is None:
        spec.problems.append(Problem("table-missing", "no table in section '%s'" % (
            "Fixed requirements" if fixed else "Rules"), bounds[0] + 1))
        return []
    header_index, header, rows = found
    if header != expected:
        spec.problems.append(Problem("table-columns", "columns must be %s, found %s" % (
            " | ".join(expected), " | ".join(header)), header_index + 1))
        return []
    entries = []
    for line_index, cells in rows:
        if len(cells) != len(expected):
            spec.problems.append(Problem("table-row", "row has %d cells, expected %d" % (len(cells), len(expected)),
                                         line_index + 1))
            continue
        entry = Entry(fixed)
        entry.line = line_index + 1
        entry.spec_id = spec.folder_id
        entry.id = cells[0]
        text, struck = mdtable.strip_strike(cells[1])
        entry.text = mdtable.unescape(text)
        entry.struck = struck
        entry.status, entry.since, entry.verify = cells[2], cells[3], cells[4]
        if fixed:
            entry.source = mdtable.unescape(cells[5])
        else:
            entry.decision_cell = cells[5]
            entry.decisions = _decision_ids(cells[5])
        entries.append(entry)
    return entries


def _parse_rationale(spec: Spec, lines: List[str], bounds: Tuple[int, int]) -> List[RationaleEntry]:
    found = mdtable.find_table(lines, bounds[0], bounds[1])
    if found is None:
        spec.problems.append(Problem("table-missing", "no table in section 'Rationale'", bounds[0] + 1))
        return []
    header_index, header, rows = found
    if header != RATIONALE_COLS:
        spec.problems.append(Problem("table-columns", "Rationale columns must be %s, found %s" % (
            " | ".join(RATIONALE_COLS), " | ".join(header)), header_index + 1))
        return []
    entries = []
    for line_index, cells in rows:
        if len(cells) != 4:
            spec.problems.append(Problem("table-row", "Rationale row has %d cells, expected 4" % len(cells),
                                         line_index + 1))
            continue
        entry = RationaleEntry()
        entry.line = line_index + 1
        entry.spec_id = spec.folder_id
        entry.struck = cells[0].strip().startswith("~~")
        entry.rules = RULE_ID_RE.findall(cells[0])
        entry.reason = mdtable.unescape(cells[1])
        entry.basis, entry.origin = cells[2], cells[3]
        entries.append(entry)
    return entries


def parse_spec_text(text: str, path: Path, kind: str, folder_id: str) -> Spec:
    """Parse the text of a ``spec.md`` (``\\n`` line endings)."""
    spec = Spec(path, kind, folder_id)
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    spec.line_count = len(lines)
    in_fence = False
    for index, line in enumerate(lines):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("# ") and not spec.title:
            spec.title = line[2:].strip()
        marker = MARKER_RE.search(line)
        if marker and spec.marker_id is None:
            spec.marker_kind, spec.marker_id = marker.group(1), marker.group(2)
        if line.startswith("## "):
            spec.headings.append((line[3:].strip(), index))
    bounds = {}
    for position, (name, index) in enumerate(spec.headings):
        end = spec.headings[position + 1][1] if position + 1 < len(spec.headings) else len(lines)
        bounds[name] = (index + 1, end)
    if "Purpose" in bounds:
        start, end = bounds["Purpose"]
        spec.purpose = "\n".join(line for line in lines[start:end]).strip()
    if "Rules" in bounds:
        spec.rules = _parse_entries(spec, lines, bounds["Rules"], False)
    if "Fixed requirements" in bounds:
        spec.fixed = _parse_entries(spec, lines, bounds["Fixed requirements"], True)
    if "Rationale" in bounds:
        spec.rationale = _parse_rationale(spec, lines, bounds["Rationale"])
    return spec


def parse_spec(path: Path, kind: str, folder_id: str) -> Spec:
    return parse_spec_text(read_text_lf(path), Path(path), kind, folder_id)


def purpose_sentence(spec: Spec) -> str:
    """First sentence of the Purpose (used for descriptions of layers)."""
    text = " ".join(spec.purpose.split())
    match = re.match(r"(.+?[.!?])(\s|$)", text)
    return match.group(1) if match else text


def rewrite_rows(path: Path, edits: Dict[int, Dict[int, str]]) -> None:
    """Edit table cells in place: ``edits[line (1-based)][column index] = new raw cell text``.

    Only the given rows are re-rendered (``| a | b |``); everything else, including the line-ending
    style, is kept. Written atomically.
    """
    text, newline = read_text(path)
    lines = text.split("\n")
    for line_number, changes in edits.items():
        cells = mdtable.split_row(lines[line_number - 1])
        if cells is None:
            raise ValueError("line %d of %s is not a table row" % (line_number, path))
        for column, value in changes.items():
            cells[column] = value
        lines[line_number - 1] = mdtable.render_row(cells)
    atomic_write_text(path, "\n".join(lines), newline)
