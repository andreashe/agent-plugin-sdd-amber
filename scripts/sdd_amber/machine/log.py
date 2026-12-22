"""Change log ``.amber/.state/log.jsonl`` (section 8.6): one JSON line per blueprint-changing command."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Iterable, Optional

from sdd_amber.machine.jsonio import now_iso

MAX_BYTES = 5 * 1024 * 1024


def log_path(root: Path) -> Path:
    return Path(root) / ".amber" / ".state" / "log.jsonl"


def rotate(path: Path) -> None:
    """Shift ``log.jsonl.N`` to ``.N+1`` and move ``log.jsonl`` to ``log.jsonl.1`` (old parts get a numeric suffix)."""
    numbers = []
    for sibling in path.parent.glob(path.name + ".*"):
        suffix = sibling.name[len(path.name) + 1:]
        if suffix.isdigit():
            numbers.append(int(suffix))
    for number in sorted(numbers, reverse=True):
        os.replace(str(path.parent / ("%s.%d" % (path.name, number))),
                   str(path.parent / ("%s.%d" % (path.name, number + 1))))
    os.replace(str(path), str(path.parent / (path.name + ".1")))


def _append_line(root: Path, path: Path, line: str, max_bytes: int) -> None:
    """Rotate when needed and append one line, under the blueprint write lock: two processes never rotate at the
    same time and lines never interleave (D00119)."""
    from sdd_amber.platform import locking
    with locking.hold(root, timeout=10):
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size >= max_bytes:
            rotate(path)
        with open(str(path), "ab") as handle:
            handle.write(line.encode("utf-8"))


def errors_path(root: Path) -> Path:
    return Path(root) / ".amber" / ".state" / "errors.jsonl"


def append_error(root: Path, command: str, argv: Iterable[str], exit_code: int, message: str) -> None:
    """Append one failed command to ``.amber/.state/errors.jsonl`` (what failed, with which arguments, why).

    Claude Code only shows "1 failed" for a shell command; this file keeps the reason. Never raises."""
    from sdd_amber.platform import locking
    try:
        line = json.dumps({"at": now_iso(), "command": command, "args": list(argv), "exitCode": exit_code,
                           "message": message[:2000]}, ensure_ascii=False) + "\n"
        _append_line(root, errors_path(root), line, 1024 * 1024)
    except (OSError, locking.LockTimeout):
        pass


def append_log(root: Path, command: str, skill: Optional[str], changed: Iterable[str], result: str,
               max_bytes: int = MAX_BYTES) -> None:
    """Append one entry; rotates the file first when it has reached ``max_bytes``."""
    from sdd_amber.platform import locking
    line = json.dumps({"at": now_iso(), "command": command, "skill": skill,
                       "changed": list(changed), "result": result}, ensure_ascii=False) + "\n"
    try:
        _append_line(root, log_path(root), line, max_bytes)
    except locking.LockTimeout:
        pass
