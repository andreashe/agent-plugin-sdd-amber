"""``behavior/overview.md`` (section 3.2)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Tuple

from sdd_amber.blueprint import mdtable
from sdd_amber.platform.fsio import read_text_lf

COLUMNS = ["Area", "Description", "Keywords"]


class OverviewRow:
    def __init__(self, area: str, description: str, keywords: str, line: int) -> None:
        self.area = area
        self.description = description
        self.keywords = keywords
        self.line = line


class Overview:
    """Parsed overview. ``rows`` are the area table rows; ``problems`` are ``(code, message)`` pairs."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.title = ""
        self.sections = []   # type: List[str]
        self.rows = []       # type: List[OverviewRow]
        self.problems = []   # type: List[Tuple[str, str]]
        self.exists = False


def parse_overview_text(text: str, path: Path) -> Overview:
    overview = Overview(path)
    overview.exists = True
    lines = text.split("\n")
    heads = []
    for index, line in enumerate(lines):
        if line.startswith("# ") and not overview.title:
            overview.title = line[2:].strip()
        if line.startswith("## "):
            heads.append((line[3:].strip(), index))
    overview.sections = [name for name, _ in heads]
    for required in ("What and why", "Areas"):
        if required not in overview.sections:
            overview.problems.append(("overview-structure", "overview.md has no section '%s'" % required))
    for position, (name, index) in enumerate(heads):
        if name != "Areas":
            continue
        end = heads[position + 1][1] if position + 1 < len(heads) else len(lines)
        found = mdtable.find_table(lines, index + 1, end)
        if found is None:
            overview.problems.append(("overview-structure", "section 'Areas' has no table"))
            break
        header_index, header, rows = found
        if header != COLUMNS:
            overview.problems.append(("overview-structure", "Areas columns must be %s" % " | ".join(COLUMNS)))
            break
        for line_index, cells in rows:
            if len(cells) == 3:
                overview.rows.append(OverviewRow(cells[0], mdtable.unescape(cells[1]), mdtable.unescape(cells[2]),
                                                 line_index + 1))
            else:
                overview.problems.append(("overview-structure", "line %d: row needs 3 cells" % (line_index + 1)))
    return overview


def parse_overview(path: Path) -> Overview:
    path = Path(path)
    if not path.is_file():
        return Overview(path)
    return parse_overview_text(read_text_lf(path), path)


def add_row_text(text: str, area: str, description: str, keywords: str) -> str:
    """Insert a row at the end of the Areas table of ``text`` (``\\n`` endings)."""
    lines = text.split("\n")
    heads = [(line[3:].strip(), i) for i, line in enumerate(lines) if line.startswith("## ")]
    for position, (name, index) in enumerate(heads):
        if name != "Areas":
            continue
        end = heads[position + 1][1] if position + 1 < len(heads) else len(lines)
        found = mdtable.find_table(lines, index + 1, end)
        if found is None:
            break
        _, _, rows = found
        last = rows[-1][0] if rows else found[0] + 1
        lines.insert(last + 1, "| %s | %s | %s |" % (area, mdtable.escape(description), mdtable.escape(keywords)))
        return "\n".join(lines)
    raise ValueError("overview.md has no Areas table")
