"""``.amber/.gitignore``: older blueprints get a missing entry when the file concerned is first written (data-96)."""
from __future__ import annotations

from pathlib import Path

from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

BASE_ENTRIES = (".state/", "status.json", "progress.json", "inbox/status.json")   # files every project has
ENTRIES = BASE_ENTRIES + ("inbox/request.json", "runtime-session-id")


def ensure_ignored(root: Path, entry: str) -> bool:
    """Add ``entry`` when it is missing; returns whether the file changed."""
    path = Path(root) / ".amber" / ".gitignore"
    text = read_text_lf(path) if path.is_file() else ""
    if entry in [line.strip() for line in text.split("\n")]:
        return False
    atomic_write_text(path, (text.rstrip("\n") + "\n" if text.strip() else "") + entry + "\n")
    return True
