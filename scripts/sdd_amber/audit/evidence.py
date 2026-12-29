"""``audit/evidence.json`` (data-97, data-98): the proof that is not a test.

Per rule the reviewer's verdict with the places (file and lines) that show it, per archived wish the lines the user
accepted as open, and the open requirements accepted for a release. Written only by the CLI; no timestamps, no user
wording. A place carries a hash of its lines: when these lines stand nowhere in the file any more, it is outdated.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from sdd_amber.machine import jsonio
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

PATH = ".amber/audit/evidence.json"
VERDICTS = ("met", "not-met", "unsure")
MAX_LINES = 80
_PLACE = re.compile(r"^(?P<file>.+?):(?P<line>\d+)(?:-(?P<end>\d+))?$")


def load(root: Path) -> Dict[str, Any]:
    empty = {"rules": {}, "wishes": {}, "accepted": {}}  # type: Dict[str, Any]
    try:
        data = json.loads(read_text_lf(Path(root) / PATH))
    except (OSError, ValueError):
        return empty
    for key in empty:
        if isinstance(data, dict) and isinstance(data.get(key), dict):
            empty[key] = data[key]
    return empty


def save(root: Path, data: Dict[str, Any]) -> str:
    body = {key: {name: data[key][name] for name in sorted(data[key])} for key in ("rules", "wishes", "accepted")}
    atomic_write_text(Path(root) / PATH, jsonio.dumps(jsonio.document("evidence", body)))
    return PATH


def _digest(lines: Iterable[str]) -> str:
    return hashlib.sha256("\n".join(line.strip() for line in lines).encode("utf-8")).hexdigest()[:16]


def make_place(root: Path, file: Any, line: Any, end: Any = None) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """``(place, None)`` for existing lines of a project file, else ``(None, problem)``."""
    if not isinstance(file, str) or not file.strip():
        return None, "a place needs a \"file\""
    base = Path(root).resolve()
    try:
        path = (base / file).resolve()
        rel = path.relative_to(base).as_posix()
    except (OSError, ValueError):
        return None, "%s is not inside the project" % file
    if not path.is_file():
        return None, "%s does not exist" % file
    if rel.startswith(".amber/"):
        return None, "%s belongs to the blueprint; name the code, test or document that shows the rule" % rel
    end = line if end is None else end
    if any(isinstance(n, bool) or not isinstance(n, int) for n in (line, end)) or line < 1 or end < line:
        return None, "%s needs a \"line\" and, for several lines, an \"endLine\" after it" % rel
    if end - line >= MAX_LINES:
        return None, "%s:%d-%d is longer than %d lines; name the part that matters" % (rel, line, end, MAX_LINES)
    try:
        lines = read_text_lf(path).split("\n")
    except (OSError, UnicodeDecodeError):
        return None, "%s is not a text file" % rel
    if end > len(lines) or not any(text.strip() for text in lines[line - 1:end]):
        return None, "%s:%d-%d has no text (the file has %d lines)" % (rel, line, end, len(lines))
    return {"file": rel, "line": line, "endLine": end, "hash": _digest(lines[line - 1:end])}, None


def parse_place(root: Path, text: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """A place written as ``file:line`` or ``file:line-line``."""
    match = _PLACE.match(text.strip())
    if not match:
        return None, "%r is not a place; write file:line or file:line-line" % text
    end = match.group("end")
    return make_place(root, match.group("file"), int(match.group("line")), int(end) if end else None)


def is_current(root: Path, place: Dict[str, Any]) -> bool:
    """True while the lines of ``place`` still stand somewhere in their file."""
    try:
        lines = read_text_lf(Path(root) / place["file"]).split("\n")
        size = int(place["endLine"]) - int(place["line"]) + 1
        first = int(place["line"]) - 1
        wanted = place["hash"]
    except (OSError, KeyError, TypeError, ValueError):
        return False
    if _digest(lines[first:first + size]) == wanted:
        return True
    return any(_digest(lines[i:i + size]) == wanted for i in range(len(lines) - size + 1))


def outdated(root: Path, entry: Dict[str, Any]) -> bool:
    places = entry.get("places") or []
    return not places or not all(is_current(root, place) for place in places)


def record_rules(root: Path, entries: Dict[str, Dict[str, Any]], known: Iterable[str]) -> List[str]:
    """Merge verdicts per rule; rules that no longer exist are dropped. Returns the changed files."""
    if not entries:
        return []
    from sdd_amber.platform import locking
    with locking.hold(root):
        data = load(root)
        keep = set(known)
        rules = {rule: item for rule, item in data["rules"].items() if rule in keep}
        rules.update({rule: item for rule, item in entries.items() if rule in keep})
        if rules == data["rules"]:
            return []
        data["rules"] = rules
        return [save(root, data)]
