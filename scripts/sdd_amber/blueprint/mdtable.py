"""Markdown table parsing with ``\\|`` escaping and ``~~strike~~`` handling."""
from __future__ import annotations

import re
from typing import List, Optional, Tuple


def split_row(line: str) -> Optional[List[str]]:
    """Split a table row into stripped raw cells (``\\|`` stays escaped). ``None`` if not a table row."""
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    cells, current, index = [], [], 1
    while index < len(stripped):
        char = stripped[index]
        if char == "\\" and index + 1 < len(stripped) and stripped[index + 1] == "|":
            current.append("\\|")
            index += 2
            continue
        if char == "|":
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(char)
        index += 1
    tail = "".join(current).strip()
    if tail:
        cells.append(tail)
    return cells


def is_separator(cells: List[str]) -> bool:
    return bool(cells) and all(re.match(r"^:?-{3,}:?$", cell) or cell == "---" for cell in cells)


def unescape(cell: str) -> str:
    return cell.replace("\\|", "|")


def escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def strip_strike(cell: str) -> Tuple[str, bool]:
    """``~~text~~`` -> ``("text", True)``; other text -> ``(text, False)``."""
    match = re.match(r"^~~(.*)~~$", cell.strip(), re.DOTALL)
    if match:
        return match.group(1).strip(), True
    return cell, False


def render_row(cells: List[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def find_table(lines: List[str], start: int, stop: int) -> Optional[Tuple[int, List[str], List[Tuple[int, List[str]]]]]:
    """Find the first table in ``lines[start:stop]``.

    Returns ``(header line index, header cells, rows)`` with ``rows`` as ``(line index, cells)``; indexes are
    0-based into ``lines``. ``None`` when there is no table (header plus separator).
    """
    index = start
    while index < stop - 1:
        header = split_row(lines[index])
        if header is not None:
            separator = split_row(lines[index + 1])
            if separator is not None and is_separator(separator):
                rows = []
                cursor = index + 2
                while cursor < stop:
                    cells = split_row(lines[cursor])
                    if cells is None:
                        break
                    rows.append((cursor, cells))
                    cursor += 1
                return index, header, rows
        index += 1
    return None
