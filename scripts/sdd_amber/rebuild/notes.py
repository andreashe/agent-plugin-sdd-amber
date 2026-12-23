"""The open points that agents note during a rebuild: at the end they become one file (rebuild-54)."""
from __future__ import annotations

from datetime import timedelta
from typing import Any, Dict, List, Tuple

from sdd_amber.blueprint import inbox as inbox_parse
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.inbox import ops
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf
from sdd_amber.runs import clock

AGENT_SOURCES = ("architect", "rebuild", "implement")
OWN_REPORTS = "rebuild-"    # report, assumptions and test doubts keep their own files
HEADING = "## Open points noted during the rebuild"


def default_file() -> str:
    return ".amber/inbox/rebuild-assumptions-%s.md" % clock.today()


def _notes(bp: Blueprint, state: Dict[str, Any]) -> List[Tuple[str, str, str]]:
    """``(file name, areas, text)`` of the notes agents wrote since the run started."""
    start = clock.parse(state.get("startedAt"))
    limit = (start - timedelta(seconds=2)).timestamp() if start else 0
    imported = {str(path).rsplit("/", 1)[-1] for path in state.get("sourceInbox") or []}
    found = []
    for path in sorted(bp.inbox_dir.glob("*.md")) if bp.inbox_dir.is_dir() else []:
        if path.name in imported or path.name.startswith(OWN_REPORTS) or path.stat().st_mtime < limit:
            continue
        text = read_text_lf(path)
        header, problems, body = inbox_parse.parse_header(text)
        if header and not problems and header["kind"] == "note" and header["source"] in AGENT_SOURCES:
            found.append((path.name, header["areas"], "\n".join(text.split("\n")[body:]).strip()))
    return found


def collect(bp: Blueprint, state: Dict[str, Any]) -> List[str]:
    """Append the notes to the assumptions file of the run and archive the single files."""
    notes = _notes(bp, state)
    if not notes:
        return []
    target = bp.root / (state.get("assumptions") or [default_file()])[-1]
    text = read_text_lf(target).rstrip("\n") if target.is_file() else \
        "---\nsource: rebuild\ndate: %s\nkind: note\nareas: \n---" % clock.today()
    parts = [text, HEADING] + ["### %s\n\n%s" % (areas or "general", body) for _, areas, body in notes]
    atomic_write_text(target, "\n\n".join(parts) + "\n")
    moved = ops.archive(bp, [str(bp.inbox_dir / name) for name, _, _ in notes], False, bp.root)
    return [bp.rel(target)] + moved["changed"]
