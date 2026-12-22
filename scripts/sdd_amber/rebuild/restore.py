"""Restore the original status and ``Since`` of ticked rules (rebuild-16, rebuild-26).

``rebuild import`` reset every ``implemented`` and ``shortcut`` rule of the target to ``planned`` / ``—`` and
remembered the original values in ``originalStatus``. When the CLI ticks a rule, the original values return; a rule that
was only planned in the source becomes ``implemented`` / ``unreleased`` (rebuild-50).
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List

from sdd_amber.blueprint import index as index_mod, spec as spec_mod
from sdd_amber.blueprint.model import Blueprint

BUILT_NOW = {"status": "implemented", "since": "unreleased"}


def restore(bp: Blueprint, state: Dict[str, Any], rule_ids: Iterable[str]) -> List[str]:
    """Rewrite the rows of the given rules that are still ``planned``. Returns the changed files."""
    original = state.get("originalStatus") or {}
    entries = bp.entry_map()
    edits = {}  # type: Dict[str, Dict[int, Dict[int, str]]]
    for rule_id in rule_ids:
        before = original.get(rule_id) or BUILT_NOW
        entry = entries.get(rule_id)
        if entry is None or entry.status != "planned":
            continue
        path = str(bp.specs[entry.spec_id].path)
        edits.setdefault(path, {})[entry.line] = {2: before.get("status") or "implemented",
                                                  3: before.get("since") or spec_mod.DASH}
    changed = []
    for path_text, rows in sorted(edits.items()):
        from pathlib import Path
        spec_mod.rewrite_rows(Path(path_text), rows)
        changed.append(bp.rel(Path(path_text)))
    if changed:
        changed += index_mod.regenerate(Blueprint(bp.root))
    return changed
