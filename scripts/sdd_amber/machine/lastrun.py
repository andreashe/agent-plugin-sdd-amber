"""Last-run files ``.amber/.state/last-run/<skill>.json`` (written by skills through the CLI)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, Optional

from sdd_amber.machine import jsonio
from sdd_amber.machine.validator import validate_named
from sdd_amber.platform.fsio import atomic_write_text


def last_run_path(root: Path, skill: str) -> Path:
    return Path(root) / ".amber" / ".state" / "last-run" / (skill + ".json")


def build_last_run(skill: str, started_at: str, ended_at: str, result: str, summary: str,
                   changed: Iterable[str], questions_asked: Iterable[str],
                   next_action: Dict[str, Any]) -> Dict[str, Any]:
    return jsonio.document("last-run", {
        "skill": skill, "startedAt": started_at, "endedAt": ended_at, "result": result,
        "summary": summary, "changed": list(changed), "questionsAsked": list(questions_asked),
        "nextAction": next_action})


def write_last_run(root: Path, skill: str, started_at: str, ended_at: Optional[str], result: str,
                   summary: str, changed: Iterable[str] = (), questions_asked: Iterable[str] = (),
                   next_action: Optional[Dict[str, Any]] = None) -> Path:
    """Validate against ``last-run.schema.json`` and write atomically. Raises ``ValueError`` when invalid."""
    document = build_last_run(skill, started_at, ended_at or jsonio.now_iso(), result, summary, changed,
                              questions_asked, next_action or {"who": "user", "what": "none", "command": None,
                                                               "ref": None, "hint": None})
    errors = validate_named(document, "last-run")
    if errors:
        raise ValueError("invalid last-run document: " + "; ".join(errors))
    path = last_run_path(root, skill)
    atomic_write_text(path, jsonio.dumps(document))
    return path
