"""``.amber/runtime-session-id``: the session of the hosted agent, one line of text, ignored by git (notify-F3)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from sdd_amber.blueprint.ignore import ensure_ignored
from sdd_amber.platform.fsio import atomic_write_text

VALID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,255}")


def session_path(root: Path) -> Path:
    return Path(root) / ".amber" / "runtime-session-id"


def read(root: Path) -> Optional[str]:
    try:
        value = session_path(root).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return None
    return value if VALID.fullmatch(value) else None


def store(root: Path, value: str) -> None:
    """Record the session. Raises ``ValueError`` for an unusable ID."""
    if not VALID.fullmatch(value):
        raise ValueError("a session ID has 1 to 256 letters, digits and . _ : -")
    ensure_ignored(root, "runtime-session-id")
    if read(root) != value:
        atomic_write_text(session_path(root), value + "\n")


def clear(root: Path) -> None:
    try:
        session_path(root).unlink()
    except FileNotFoundError:
        pass
