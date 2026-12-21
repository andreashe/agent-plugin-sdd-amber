"""``.amber/.state/progress-history.jsonl``: one line per finished step of every run (section 8.6.1).

Line: ``{"at", "kind", "run", "phase", "durationSeconds", "rules"}``. Used for the estimate of phases that have no
finished step in the current run. Local data; unreadable lines are ignored.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from sdd_amber.runs import clock


def history_path(root: Path) -> Path:
    return Path(root) / ".amber" / ".state" / "progress-history.jsonl"


def append(root: Path, kind: str, run_id: str, phase: str, duration: Any, rules: int) -> None:
    path = history_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = {"at": clock.now_iso(), "kind": kind, "run": run_id, "phase": phase,
            "durationSeconds": int(duration or 0), "rules": int(rules or 0)}
    with open(str(path), "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(line, ensure_ascii=False) + "\n")


def read(root: Path) -> List[Dict[str, Any]]:
    path = history_path(root)
    if not path.is_file():
        return []
    lines = []  # type: List[Dict[str, Any]]
    with open(str(path), encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            try:
                item = json.loads(raw)
            except ValueError:
                continue
            if isinstance(item, dict) and isinstance(item.get("phase"), str) and isinstance(
                    item.get("durationSeconds"), int):
                lines.append(item)
    return lines
