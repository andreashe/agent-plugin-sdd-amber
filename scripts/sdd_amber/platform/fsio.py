"""Atomic UTF-8 file writes that keep the line-ending style of an existing file (section 8)."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Optional, Tuple, Union

PathLike = Union[str, "os.PathLike[str]"]


def detect_newline(raw: bytes) -> str:
    """``"\\r\\n"`` when CRLF is the dominant line ending of ``raw``, else ``"\\n"``."""
    crlf = raw.count(b"\r\n")
    lf = raw.count(b"\n") - crlf
    return "\r\n" if crlf > lf else "\n"


def read_text(path: PathLike) -> Tuple[str, str]:
    """Read a UTF-8 file (BOM tolerated). Returns ``(text with \\n line endings, newline style)``."""
    with open(str(path), "rb") as handle:
        raw = handle.read()
    newline = detect_newline(raw)
    text = raw.decode("utf-8-sig", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n") if "\r" in text else text, newline


def read_text_lf(path: PathLike) -> str:
    """Read a UTF-8 file and normalise line endings to ``\\n``."""
    return read_text(path)[0]


def _replace(source: str, target: str, attempts: int = 40) -> None:
    """``os.replace`` that waits for a reader: on Windows replacing a file that another process has open fails with
    ``PermissionError`` for a moment (virus scanners, editors, a parallel ``sdd-amber`` reading it). D00119."""
    import time
    for attempt in range(attempts):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(0.05)


def atomic_write_text(path: PathLike, text: str, newline: Optional[str] = None) -> None:
    """Write ``text`` (``\\n`` line endings) atomically as UTF-8.

    ``newline`` is ``"\\n"`` or ``"\\r\\n"``; when ``None`` the style of an existing file is kept
    (new files use ``\\n``). Parent folders are created. A symbolic link is written through to its target.
    """
    target = Path(os.path.realpath(str(path))) if os.path.islink(str(path)) else Path(str(path))
    target.parent.mkdir(parents=True, exist_ok=True)
    if newline is None:
        newline = "\n"
        if target.exists():
            with open(str(target), "rb") as handle:
                newline = detect_newline(handle.read())
    data = text.replace("\r\n", "\n")
    if newline == "\r\n":
        data = data.replace("\n", "\r\n")
    handle_fd, temp_name = tempfile.mkstemp(prefix=".tmp-" + target.name[:40] + "-", dir=str(target.parent))
    try:
        with os.fdopen(handle_fd, "wb") as handle:
            handle.write(data.encode("utf-8"))
            handle.flush()
            try:
                os.fsync(handle.fileno())
            except OSError:
                pass
        _replace(temp_name, str(target))
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
