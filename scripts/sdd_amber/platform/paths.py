"""Path normalisation: forward slashes everywhere, Windows drive letters and Git Bash forms included."""
from __future__ import annotations

import os
import re
from typing import Optional

_DRIVE_RE = re.compile(r"^[A-Za-z]:")
_GITBASH_RE = re.compile(r"^/([A-Za-z])(/|$)")


def normalize(path: str, windows: Optional[bool] = None) -> str:
    """Normalise a path string to forward slashes without ``.`` segments or doubled slashes.

    ``/c/Users/x`` (Git Bash) and ``C:\\Users\\x`` both become ``C:/Users/x`` when ``windows`` is true
    (default: running on Windows). ``..`` segments are resolved where possible. A trailing slash is dropped.
    """
    if windows is None:
        windows = os.name == "nt"
    text = path.replace("\\", "/")
    if windows:
        match = _GITBASH_RE.match(text)
        if match:
            text = match.group(1).upper() + ":/" + text[match.end():]
    drive = ""
    if _DRIVE_RE.match(text):
        drive = text[0].upper() + ":"
        text = text[2:]
    absolute = text.startswith("/")
    parts = []
    for part in text.split("/"):
        if part in ("", "."):
            continue
        if part == ".." and parts and parts[-1] != "..":
            parts.pop()
        elif part == ".." and absolute:
            continue
        else:
            parts.append(part)
    return drive + ("/" if absolute else "") + "/".join(parts)


def is_absolute(path: str) -> bool:
    text = path.replace("\\", "/")
    return text.startswith("/") or bool(_DRIVE_RE.match(text))


def relative_to(root: str, path: str, windows: Optional[bool] = None) -> Optional[str]:
    """``path`` relative to ``root`` (both normalised; drive letters compared case-insensitively on Windows).

    Returns ``None`` when ``path`` is outside ``root``; ``""`` when it is the root itself.
    """
    if windows is None:
        windows = os.name == "nt"
    base = normalize(root, windows).rstrip("/")
    target = normalize(path, windows)
    if windows or _DRIVE_RE.match(base):
        cmp_base, cmp_target = base.lower(), target.lower()
    else:
        cmp_base, cmp_target = base, target
    if cmp_target == cmp_base:
        return ""
    if cmp_target.startswith(cmp_base + "/"):
        return target[len(base) + 1:]
    return _relative_by_real_path(base, target, windows)


def _relative_by_real_path(base: str, target: str, windows: bool) -> Optional[str]:
    """Second chance for a path that looks outside the root: compare after resolving symbolic links and junctions.

    One folder can have several names (on Windows ``C:/Users/me/development`` may be a link to ``D:/development``, and
    a session can be started through either name). Only called when the plain comparison found no match.
    """
    try:
        real_base = normalize(os.path.realpath(base), windows).rstrip("/")
        real_target = normalize(os.path.realpath(target), windows)
    except (OSError, ValueError):
        return None
    cmp_base, cmp_target = (real_base.lower(), real_target.lower()) if windows else (real_base, real_target)
    if cmp_target == cmp_base:
        return ""
    if cmp_target.startswith(cmp_base + "/"):
        return real_target[len(real_base) + 1:]
    return None
