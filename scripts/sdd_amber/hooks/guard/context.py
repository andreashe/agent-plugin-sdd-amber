"""What one guard decision needs: the project, the caller, the run, the test lock and path helpers.

Everything is read lazily, so a call that needs only policy A never opens a state file. Paths are compared as
normalised absolute strings with forward slashes; on Windows the comparison is case-insensitive (rule hooks-7).
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from sdd_amber.platform import globbing, paths

GLOB_CHARS = "*?[{"
NULL_DEVICES = {"/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty", "nul", "con", "/dev/zero"}


class Target:
    """A resolved path: ``abs`` (normalised, absolute) and ``rel`` (project-relative, ``None`` outside the root,
    ``""`` for the root itself)."""

    def __init__(self, abs_path: str, rel: Optional[str]) -> None:
        self.abs = abs_path
        self.rel = rel

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "Target(%r, %r)" % (self.abs, self.rel)


class Context:
    def __init__(self, root: str, config: Dict[str, Any], data: Dict[str, Any],
                 windows: Optional[bool] = None) -> None:
        self.windows = (os.name == "nt") if windows is None else windows
        self.root = paths.normalize(str(root), self.windows)
        self.config = config
        self.tool = data.get("tool_name") if isinstance(data.get("tool_name"), str) else ""
        tool_input = data.get("tool_input")
        self.tool_input = tool_input if isinstance(tool_input, dict) else {}
        cwd = data.get("cwd") if isinstance(data.get("cwd"), str) else ""
        self.cwd = self._absolute(cwd, self.root) if cwd else self.root
        agent_type = data.get("agent_type") if isinstance(data.get("agent_type"), str) else ""
        agent_id = data.get("agent_id")
        suffix = agent_type.rsplit(":", 1)[-1].strip().lower()
        # D00042: an amber agent type counts only inside a subagent (agent_id present). A main thread started with
        # `claude --agent sdd-amber:amber-x` carries the agent type without an agent_id and is the main conversation.
        self.has_agent_id = isinstance(agent_id, str) and bool(agent_id.strip())
        self.agent = suffix if suffix.startswith("amber-") and self.has_agent_id else None
        self.subagent = self.has_agent_id
        self._run = None  # type: Any
        self._run_read = False
        self._lock = None  # type: Any
        self._lock_read = False

    # --- paths ---------------------------------------------------------------------------------------------------
    def _absolute(self, text: str, base: str) -> str:
        if text.startswith("~"):
            text = os.path.expanduser(text)
        if not paths.is_absolute(text) and not (self.windows and text.replace("\\", "/").startswith("/")):
            text = base.rstrip("/") + "/" + text
        return paths.normalize(text, self.windows)

    def fold(self, text: str) -> str:
        return text.lower() if self.windows else text

    def resolve(self, text: str, base: Optional[str] = None) -> Target:
        absolute = self._absolute(text, base or self.cwd)
        return Target(absolute, self.relative(absolute))

    def relative(self, absolute: str) -> Optional[str]:
        return paths.relative_to(self.root, absolute, self.windows)

    def is_null_device(self, text: str) -> bool:
        lowered = text.replace("\\", "/").lower()
        return lowered in NULL_DEVICES or lowered.startswith("/dev/fd/") or lowered.startswith("/proc/self/fd/")

    def under(self, path: str, base: str) -> bool:
        """``path`` equals ``base`` or lies below it (both absolute, normalised)."""
        p, b = self.fold(path).rstrip("/"), self.fold(base).rstrip("/")
        return p == b or p.startswith(b + "/") or (b.endswith(":") and p.startswith(b + "/"))

    # --- patterns ------------------------------------------------------------------------------------------------
    def clean_pattern(self, pattern: str) -> Optional[str]:
        """A project-relative pattern (absolute patterns inside the root are made relative; others dropped)."""
        text = pattern.strip().replace("\\", "/")
        if not text:
            return None
        if paths.is_absolute(text):
            rel = self.relative(text)
            if rel is None:
                return None
            text = rel
        while text.startswith("./"):
            text = text[2:]
        if text.endswith("/"):
            text = text.rstrip("/") + "/**"
        return text or None

    def matches(self, patterns: List[str], rel: Optional[str]) -> bool:
        """Does ``rel`` match one of ``patterns``? A pattern without glob characters also covers everything below
        it (a folder named in ``.lock-tests`` locks its files)."""
        if rel is None:
            return False
        target = self.fold(rel)
        for raw in patterns:
            if not isinstance(raw, str):
                continue
            pattern = self.clean_pattern(raw)
            if pattern is None:
                continue
            pattern = self.fold(pattern)
            if globbing.match(pattern, target):
                return True
            if not any(c in pattern for c in GLOB_CHARS) and target.startswith(pattern.rstrip("/") + "/"):
                return True
        return False

    def list_setting(self, *keys: str) -> List[str]:
        value = self.config  # type: Any
        for key in keys:
            value = value.get(key) if isinstance(value, dict) else None
        if isinstance(value, str):
            return [value]
        return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []

    @property
    def test_paths(self) -> List[str]:
        return self.list_setting("testPaths")

    @property
    def protected_paths(self) -> List[str]:
        return self.list_setting("rebuild", "protectedPaths")

    # --- test lock -----------------------------------------------------------------------------------------------
    @property
    def test_guard(self) -> bool:
        hooks = self.config.get("hooks")
        return not (isinstance(hooks, dict) and hooks.get("testGuard") is False)

    @property
    def lock_patterns(self) -> Optional[List[str]]:
        """Patterns of ``.amber/.lock-tests`` (an empty file locks ``testPaths``); ``None`` without the file or
        with the test guard switched off."""
        if not self._lock_read:
            self._lock_read = True
            if self.test_guard:
                path = os.path.join(self.root, ".amber", ".lock-tests")
                try:
                    with open(path, "rb") as handle:
                        text = handle.read().decode("utf-8-sig", errors="replace")
                except OSError:
                    text = None
                if text is not None:
                    lines = [line.strip() for line in text.splitlines()]
                    patterns = [line for line in lines if line and not line.startswith("#")]
                    self._lock = patterns or list(self.test_paths)
        return self._lock

    def locked(self, rel: Optional[str]) -> bool:
        patterns = self.lock_patterns
        return bool(patterns) and self.matches(patterns, rel)

    # --- run -----------------------------------------------------------------------------------------------------
    @property
    def run(self) -> Optional[Dict[str, Any]]:
        """``{kind, skeletonDone, source, oldCode}`` of a run with status ``running`` (same view as
        ``runs.live.guard_info``, read directly to keep the hook light). An unreadable state file counts as no run."""
        if not self._run_read:
            self._run_read = True
            self._run = self._read_run()
        return self._run

    def _read_run(self) -> Optional[Dict[str, Any]]:
        rebuild = _read_json(os.path.join(self.root, ".amber", "rebuild-state.json"))
        if isinstance(rebuild, dict) and rebuild.get("state") == "running":
            steps = rebuild.get("steps") if isinstance(rebuild.get("steps"), list) else []
            skeleton = any(isinstance(s, dict) and s.get("id") == "skeleton" and s.get("state") == "done"
                           for s in steps)
            options = rebuild.get("options") if isinstance(rebuild.get("options"), dict) else {}
            source = options.get("source") if isinstance(options.get("source"), str) else None
            old_code = options.get("oldCode") if isinstance(options.get("oldCode"), str) else None
            return {"kind": "rebuild", "skeletonDone": skeleton,
                    "source": self._absolute(source, self.root) if source and source.strip() else None,
                    "oldCode": old_code}
        implement = _read_json(os.path.join(self.root, ".amber", ".state", "implement-state.json"))
        if isinstance(implement, dict) and implement.get("state") == "running":
            return {"kind": "implement", "skeletonDone": False, "source": None, "oldCode": None}
        return None

    def source_read_denied(self) -> Optional[str]:
        """The old-code folder when the caller may not read it now (rebuild running, section 5.10.3), else None."""
        run = self.run
        if not run or run["kind"] != "rebuild" or not run.get("source"):
            return None
        if run.get("oldCode") == "reference-only" and self.agent == "amber-architect":
            return None
        return run["source"]


def _read_json(path: str) -> Any:
    try:
        with open(path, "rb") as handle:
            return json.loads(handle.read().decode("utf-8-sig"))
    except (OSError, ValueError):
        return None
