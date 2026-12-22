"""Shared helpers of the hooks. Light imports only (no blueprint parser)."""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber import SUPPORTED_FORMAT_VERSION
from sdd_amber.platform import paths

MAX_OUTPUT = 9000
TRUNCATION_SUFFIX = "\n[truncated: run `sdd-amber status` for the full picture]"
LOG_MAX_AGE_SECONDS = 7 * 24 * 3600


class HookInput:
    """The parsed hook input (JSON on stdin). A missing or broken input behaves like ``{}``."""

    def __init__(self, text: str) -> None:
        data = None  # type: Any
        try:
            data = json.loads(text) if text and text.strip() else None
        except ValueError:
            data = None
        self.data = data if isinstance(data, dict) else {}

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def text(self, key: str) -> str:
        value = self.data.get(key)
        return value if isinstance(value, str) else ""

    @property
    def session_id(self) -> str:
        return self.text("session_id")

    @property
    def tool_name(self) -> str:
        return self.text("tool_name")

    @property
    def tool_input(self) -> Dict[str, Any]:
        value = self.data.get("tool_input")
        return value if isinstance(value, dict) else {}

    @property
    def stop_hook_active(self) -> bool:
        return self.data.get("stop_hook_active") is True


def find_root(hook_input: HookInput, env: Dict[str, str], fallback_cwd: str) -> Optional[Path]:
    """The blueprint root: walk up from the ``cwd`` of the hook input, then from ``CLAUDE_PROJECT_DIR``, then from the
    current directory (rule hooks-6). The first directory that contains ``.amber/amber.json`` wins."""
    for start in (hook_input.text("cwd"), env.get("CLAUDE_PROJECT_DIR", ""), fallback_cwd):
        if not start:
            continue
        current = paths.normalize(start)
        if not paths.is_absolute(current):
            current = paths.normalize(os.path.join(fallback_cwd, start))
        while True:
            try:
                if os.path.isfile(os.path.join(current, ".amber", "amber.json")):
                    return Path(current)
            except OSError:
                pass
            parent = paths.normalize(current + "/..")
            if parent == current or not parent:
                break
            current = parent
    return None


def load_config(root: Path) -> Optional[Dict[str, Any]]:
    """``amber.json`` as a dict, or ``None`` when it is broken or its format version is too new (rule hooks-2).
    An outdated or missing ``formatVersion`` still works (only the session line mentions it)."""
    try:
        with open(str(Path(root) / ".amber" / "amber.json"), "rb") as handle:
            data = json.loads(handle.read().decode("utf-8-sig"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    version = data.get("formatVersion")
    if isinstance(version, int) and not isinstance(version, bool) and version > SUPPORTED_FORMAT_VERSION:
        return None
    return data


def switch_on(config: Dict[str, Any], key: str) -> bool:
    """``amber.json`` -> ``hooks.<key>``; a missing key means on (rule hooks-5)."""
    hooks = config.get("hooks")
    return not (isinstance(hooks, dict) and hooks.get(key) is False)


def clip(text: str, limit: int = MAX_OUTPUT) -> str:
    """Cut ``text`` to ``limit`` characters including the suffix that points to ``sdd-amber status`` (D00047)."""
    if len(text) <= limit:
        return text
    return text[:limit - len(TRUNCATION_SUFFIX)] + TRUNCATION_SUFFIX


def state_dir(root: Path) -> Path:
    return Path(root) / ".amber" / ".state"


def safe_name(session_id: str) -> str:
    """A session ID usable in a file name."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "_", session_id or "")[:100]
    return cleaned or "unknown"


def edit_log_path(root: Path, session_id: str) -> Path:
    return state_dir(root) / ("edits-%s.json" % safe_name(session_id))


def read_json(path: Path) -> Any:
    try:
        with open(str(path), "rb") as handle:
            return json.loads(handle.read().decode("utf-8-sig"))
    except (OSError, ValueError):
        return None


def write_json(path: Path, data: Any) -> None:
    from sdd_amber.platform.fsio import atomic_write_text
    atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n", "\n")


def read_edit_log(root: Path, session_id: str) -> List[str]:
    data = read_json(edit_log_path(root, session_id))
    files = data.get("files") if isinstance(data, dict) else None
    return [f for f in files if isinstance(f, str)] if isinstance(files, list) else []


def append_edit_log(root: Path, session_id: str, rel: str) -> None:
    """Add one file to the session's edit log. Parallel agents of one session share the log: the read and the write
    happen under the blueprint write lock, so no entry is lost (D00119)."""
    from sdd_amber.platform import locking
    try:
        with locking.hold(root, timeout=10):
            files = read_edit_log(root, session_id)
            if rel not in files:
                files.append(rel)
                write_json(edit_log_path(root, session_id), {"sessionId": session_id, "files": files})
    except locking.LockTimeout:
        pass


def clear_edit_log(root: Path, session_id: str) -> None:
    try:
        os.unlink(str(edit_log_path(root, session_id)))
    except OSError:
        pass


def delete_old_edit_logs(root: Path, now: Optional[float] = None) -> int:
    """Delete ``edits-*.json`` older than 7 days from ``.amber/.state/`` (rule hooks-20)."""
    folder = state_dir(root)
    deleted = 0
    cutoff = (now if now is not None else time.time()) - LOG_MAX_AGE_SECONDS
    try:
        names = os.listdir(str(folder))
    except OSError:
        return 0
    for name in names:
        if name.startswith("edits-") and name.endswith(".json"):
            path = folder / name
            try:
                if os.path.getmtime(str(path)) < cutoff:
                    os.unlink(str(path))
                    deleted += 1
            except OSError:
                pass
    return deleted


def relative_path(root: Path, file_path: str) -> Optional[str]:
    """Project-relative path with forward slashes, or ``None`` when the file lies outside the project (hooks-7)."""
    if not file_path:
        return None
    text = file_path
    if not paths.is_absolute(text):
        text = os.path.join(str(root), text)
    rel = paths.relative_to(str(root), text)
    return rel if rel else None


def run_state_exists(root: Path) -> bool:
    return (Path(root) / ".amber" / "rebuild-state.json").is_file() or \
        (Path(root) / ".amber" / ".state" / "implement-state.json").is_file()


def block(reason: str) -> str:
    return json.dumps({"decision": "block", "reason": clip(reason)}, ensure_ascii=False)


def split_result(items: List[str], limit: int = 40) -> Tuple[List[str], int]:
    return items[:limit], max(0, len(items) - limit)
