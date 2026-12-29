"""Line coverage of a wish (resolve-62 .. resolve-66): every content line of a note leads to a requirement or has a
reason, and a fresh reviewer confirms the meaning.

``audit new`` records which lines its requirements name, ``audit lines --settle`` records reasons; both go to the local
ledger ``.amber/.state/coverage/<note>.json``, which starts again when the note changes. The reviewer writes its verdicts
to ``.amber/.state/review/wish-<note>.json``; they count only for exactly the requirements they name, so a correction
always needs a new check. No text of the note is copied anywhere.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from sdd_amber.audit import wording
from sdd_amber.blueprint import inbox as inbox_parse
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import jsonio
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

VERDICTS = ("met", "missing", "different", "unsure")
PEOPLE = ("human", "external")
INTERNAL = tuple(name for name in inbox_parse.SOURCES if name not in PEOPLE)
NO_WISH_KINDS = ("finding", "question", "report")
_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)


def switched_on(config: Dict[str, Any]) -> bool:
    section = config.get("resolve") if isinstance(config.get("resolve"), dict) else {}
    return section.get("wishCheck", True) is not False


def is_wish(path: Path) -> bool:
    """A note of a person or another system; a file without a header was dropped there by a person."""
    try:
        header, _problems, _line = inbox_parse.parse_header(read_text_lf(path))
    except (OSError, UnicodeDecodeError):
        return False
    if not header:
        return True
    return header.get("source", "human") not in INTERNAL and header.get("kind") not in NO_WISH_KINDS


def content_lines(text: str) -> List[int]:
    """Numbers of the lines that can hold a wish."""
    blanked = _COMMENT.sub(lambda m: "\n" * m.group().count("\n"), text.replace("\r\n", "\n"))
    lines = wording.split_lines(blanked)
    start = 0
    if lines and lines[0].strip() == "---":
        for number in range(1, len(lines)):
            if lines[number].strip() == "---":
                start = number + 1
                break
    found = []       # type: List[int]
    heading = None   # type: Optional[int]
    for number, line in enumerate(lines[start:], start + 1):
        if not wording.words(line) or line.lstrip().startswith("```"):
            continue
        if re.match(r"\s{0,3}#{1,6}\s", line):
            if heading is not None:
                found.append(heading)        # a heading without text below it is a wish of its own
            heading = number
            continue
        heading = None
        found.append(number)
    if heading is not None:
        found.append(heading)
    return sorted(found)


def parse_numbers(text: str) -> List[int]:
    """``"3-5,8"`` -> ``[3, 4, 5, 8]``; raises ``ValueError``."""
    found = []  # type: List[int]
    for part in text.replace(" ", "").split(","):
        match = re.fullmatch(r"(\d{1,6})(?:-(\d{1,6}))?", part)
        if not match or int(match.group(2) or match.group(1)) < int(match.group(1)):
            raise ValueError("%r is not a list of line numbers like 3-5,8" % text)
        found += range(int(match.group(1)), int(match.group(2) or match.group(1)) + 1)
    return sorted(set(found))


# --- the ledger ---------------------------------------------------------------------------------------------------

def _hash(path: Path) -> str:
    return hashlib.sha256(read_text_lf(path).encode("utf-8")).hexdigest()


def ledger_path(root: Path, name: str) -> Path:
    return Path(root) / ".amber" / ".state" / "coverage" / (name + ".json")


def check_file(name: str) -> str:
    return ".amber/.state/review/wish-%s.json" % name


def _read_json(path: Path) -> Any:
    try:
        return json.loads(read_text_lf(path))
    except (OSError, ValueError):
        return None


def _ledger(root: Path, path: Path) -> Dict[str, Any]:
    data = _read_json(ledger_path(root, path.name))
    current = _hash(path)
    if isinstance(data, dict) and data.get("hash") == current and isinstance(data.get("requirements"), dict) and \
            isinstance(data.get("settled"), dict):
        return {"hash": current, "requirements": data["requirements"], "settled": data["settled"]}
    return {"hash": current, "requirements": {}, "settled": {}}


def _store(root: Path, path: Path, ledger: Dict[str, Any]) -> None:
    atomic_write_text(ledger_path(root, path.name), jsonio.dumps(ledger))


def record_requirement(root: Path, path: Path, requirement_lines: Dict[str, List[int]]) -> None:
    """Remember the lines of the note ``path`` that the requirements of a new event name."""
    ledger = _ledger(root, path)
    ledger["requirements"].update({req: sorted(set(numbers)) for req, numbers in requirement_lines.items()})
    _store(root, path, ledger)


def settle(root: Path, path: Path, numbers: Iterable[int], reason: str) -> None:
    ledger = _ledger(root, path)
    for number in numbers:
        ledger["settled"][str(number)] = reason
    _store(root, path, ledger)


def forget(root: Path, name: str) -> None:
    for path in (ledger_path(root, name), Path(root) / check_file(name)):
        try:
            path.unlink()
        except OSError:
            pass


# --- the report ---------------------------------------------------------------------------------------------------

def _verdicts(root: Path, path: Path, wanted: List[int], requirements: List[str]
              ) -> Tuple[Dict[int, Dict[str, Any]], Optional[str]]:
    rel = check_file(path.name)
    data = _read_json(Path(root) / rel)
    if data is None:
        return {}, "no reviewer has compared the wish with its requirements yet (%s)" % rel
    items = data.get("lines") if isinstance(data, dict) else None
    named = data.get("requirements") if isinstance(data, dict) else None
    if not isinstance(items, list) or not isinstance(named, list):
        return {}, '%s must be {"requirements": [...], "lines": [{"line", "verdict", "problem"}]}' % rel
    if sorted(str(n) for n in named) != sorted(requirements):
        return {}, "the requirements changed after the last comparison; it is needed again"
    found = {}  # type: Dict[int, Dict[str, Any]]
    for item in items:
        if not isinstance(item, dict) or item.get("verdict") not in VERDICTS or not isinstance(item.get("line"), int):
            return {}, "%s: every line needs \"line\" and a \"verdict\" of %s" % (rel, ", ".join(VERDICTS))
        found[item["line"]] = item
    left = [str(n) for n in wanted if n not in found]
    if left:
        return found, "%s has no verdict for line %s" % (rel, ", ".join(left))
    return found, None


def report(bp: Blueprint, path: Path) -> Dict[str, Any]:
    """State of every content line: ``open`` (nothing covers it), ``unchecked``, ``rejected`` or ``ok``."""
    ledger = _ledger(bp.root, path)
    wanted = content_lines(read_text_lf(path))
    requirements = sorted(ledger["requirements"])
    verdicts, problem = _verdicts(bp.root, path, wanted, requirements)
    rows = []
    for number in wanted:
        names = [req for req in requirements if number in ledger["requirements"][req]]
        reason = ledger["settled"].get(str(number))
        verdict = verdicts.get(number)
        if not names and not reason:
            state = "open"
        elif verdict is None:
            state = "unchecked"
        else:
            state = "ok" if verdict["verdict"] == "met" else "rejected"
        rows.append({"line": number, "state": state, "requirements": names, "reason": reason,
                     "verdict": verdict["verdict"] if verdict else None,
                     "problem": (str(verdict.get("problem") or "").strip() or None) if verdict else None})
    gaps = [row["line"] for row in rows if row["state"] != "ok"]
    return {"file": bp.rel(path), "required": switched_on(bp.config) and is_wish(path), "requirements": requirements, "lines": rows, "gaps": gaps,
            "checkFile": check_file(path.name), "checkProblem": problem if wanted else None, "complete": not gaps}


def gap_text(document: Dict[str, Any]) -> str:
    """One line that names the gaps by number, never the text of the wish."""
    texts = {"open": "without a requirement or a reason", "rejected": "rejected by the reviewer",
             "unchecked": "not compared by a reviewer"}
    parts = []
    for state in ("open", "rejected", "unchecked"):
        numbers = [str(row["line"]) for row in document["lines"] if row["state"] == state]
        if numbers:
            parts.append("line %s %s" % (", ".join(numbers), texts[state]))
    return "; ".join(parts)
