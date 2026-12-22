"""What an export tells about a blueprint: build order, shortcuts, rules a rebuild cannot verify mechanically."""
from __future__ import annotations

from typing import Dict, List, Optional

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.platform.testresults import scan_tags

LATE_AREAS = ("api", "integrations")


def _applicable(bp: Blueprint, area: str) -> bool:
    item = bp.specs.get(area)
    if item is None:
        return False
    live = [e for e in item.entries if e.status != "removed"]
    return bool(live) or not item.purpose.strip().lower().startswith("not applicable")


def proposed_build_order(bp: Blueprint) -> List[str]:
    """``data`` first, then the areas in overview order, ``api`` and ``integrations`` last; areas whose spec is
    'Not applicable' and has no rules are left out."""
    areas = [name for name in bp.area_folders if _applicable(bp, name)]
    ordered = [row.area for row in bp.overview.rows if row.area in areas]
    ordered += [name for name in areas if name not in ordered]
    first = [name for name in ordered if name == "data"]
    last = [name for name in LATE_AREAS if name in ordered]
    return first + [name for name in ordered if name not in first and name not in last] + last


def shortcuts(bp: Blueprint, keep_layers: Optional[List[str]] = None) -> Dict[str, List[str]]:
    """Rules and decisions with status ``shortcut`` in areas and in the layers set to keep (all layers when the
    choice is not known yet)."""
    def counts(owner: str) -> bool:
        if owner in bp.area_folders:
            return True
        return keep_layers is None or owner in keep_layers
    rules = [e.id for e in bp.all_entries() if e.status == "shortcut" and counts(e.spec_id)]
    decisions = [d.effective_id for d in bp.decisions if d.status == "shortcut" and counts(d.owner)]
    return {"rules": rules, "decisions": decisions}


def informational(bp: Blueprint) -> Dict[str, List[str]]:
    config = bp.config
    try:
        tags = scan_tags(bp.root, [str(p) for p in config.get("testPaths") or []], config.get("testRuleTagPattern"))
    except ValueError:
        tags = {}
    without, review = [], []
    for entry in bp.all_entries():
        if entry.status == "removed" or entry.struck:
            continue
        if entry.verify == "review":
            review.append(entry.id)
        elif entry.id not in tags:
            without.append(entry.id)
    return {"rulesWithoutTest": without, "reviewRules": review}
