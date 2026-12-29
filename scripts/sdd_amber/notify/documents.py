"""The documents that can be delivered and what is new in them for one target."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, List, Mapping, Optional, Tuple

FILES = {"status": "status.json", "progress": "progress.json", "audit": "audit/index.json",
         "request": "inbox/request.json", "inbox": "inbox/status.json"}
RUN_STATES = (("implement", ".state/implement-state.json"), ("rebuild", "rebuild-state.json"))
LOG = ".state/log.jsonl"
FIRST_LOG_ENTRIES = 100   # a new target does not get the whole history


class Item:
    """One document to deliver. ``mark`` is what is remembered after the delivery, under ``key``."""

    def __init__(self, kind: str, key: str, rel: str, time: str, content: Any, mark: Any) -> None:
        self.kind, self.key, self.rel, self.time, self.content, self.mark = kind, key, rel, time, content, mark


def digest(content: Any) -> str:
    """Hash of a document without its generation time (notify-2)."""
    if isinstance(content, dict):
        content = {key: value for key, value in content.items() if key != "generatedAt"}
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _time(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime).astimezone().replace(microsecond=0).isoformat()


def _paths(amber: Path, kind: str) -> List[Tuple[str, Path]]:
    if kind in FILES:
        return [(kind, amber / FILES[kind])]
    if kind == "last-run":
        return [("last-run/" + p.stem, p) for p in sorted((amber / ".state" / "last-run").glob("*.json"))]
    if kind == "run-state":
        return [("run-state/" + name, amber / rel) for name, rel in RUN_STATES]
    return []


def _document(amber: Path, kind: str, key: str, path: Path, sent: Mapping[str, Any], force: bool) -> Optional[Item]:
    try:
        content = json.loads(path.read_text(encoding="utf-8-sig"))
        time = _time(path)
    except (OSError, ValueError):   # missing, or being replaced right now: the next command delivers it
        return None
    mark = digest(content)
    if not force and sent.get(key) == mark:
        return None
    return Item(kind, key, ".amber/" + path.relative_to(amber).as_posix(), time, content, mark)


def _log(amber: Path, sent: Mapping[str, Any]) -> Optional[Item]:
    path, start = amber / LOG, sent.get("log")
    try:
        first = not isinstance(start, int) or start > path.stat().st_size   # never delivered, or the log was rotated
        with open(str(path), "rb") as handle:
            handle.seek(0 if first else start)
            raw = handle.read()
        time = _time(path)
    except OSError:
        return None
    raw = raw[:raw.rfind(b"\n") + 1]
    entries = []
    for line in raw.decode("utf-8", errors="replace").splitlines():
        try:
            entries.append(json.loads(line))
        except ValueError:
            continue
    if not entries:
        return None
    if first:
        entries = entries[-FIRST_LOG_ENTRIES:]
    return Item("log", "log", ".amber/" + LOG, time, {"entries": entries}, (0 if first else start) + len(raw))


def changed(root: Path, kinds: Iterable[str], sent: Mapping[str, Any], force: bool = False) -> List[Item]:
    """The documents of ``kinds`` that differ from what ``sent`` remembers (all of them with ``force``)."""
    amber = Path(root) / ".amber"
    found = []  # type: List[Optional[Item]]
    for kind in dict.fromkeys(kinds):
        if kind == "log":
            found.append(_log(amber, {} if force else sent))
        else:
            found += [_document(amber, kind, key, path, sent, force) for key, path in _paths(amber, kind)]
    return [item for item in found if item is not None]
