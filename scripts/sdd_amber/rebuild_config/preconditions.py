"""Preconditions of ``rebuild-config`` (section 5.9) and the proposals the skill shows.

1. ``validate`` reports no errors, otherwise stop.
2. The inbox is empty, otherwise stop and recommend ``/sdd-amber:resolve`` unless ``inboxOverride`` is set; the
   open items are then listed in the rebuild report (rebuild-config-3).
3. Informational: rules without a test and ``Verify: review`` rules (behavior that cannot be verified mechanically).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sdd_amber.blueprint import validate as validate_mod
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


def check(bp: Blueprint, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Run the preconditions. ``stop`` is ``None`` when the configuration may be written."""
    issues = validate_mod.validate(bp)
    errors = [i.to_json() for i in validate_mod.errors_of(issues)]
    inbox = bp.inbox_summary()
    open_items = [bp.rel(p) for p in bp.inbox_files()]
    inbox_open = inbox["state"] != "empty"
    override = bool(((data or {}).get("options") or {}).get("inboxOverride"))
    stop = None  # type: Optional[str]
    if errors:
        stop = "validation reports %d error(s); fix them first (sdd-amber validate)" % len(errors)
    elif inbox_open and not override:
        stop = ("the inbox is not empty (%s); run /sdd-amber:resolve first, or choose to continue anyway "
                "(inbox-override: yes)" % inbox["state"])
    keep = None
    if data is not None:
        keep = [name for name, value in (data.get("layers") or {}).items() if value == "keep"]
    info = informational(bp)
    return {"stop": stop, "errors": errors, "inbox": inbox, "inboxOpen": inbox_open, "inboxItems": open_items,
            "inboxOverride": override, "rulesWithoutTest": info["rulesWithoutTest"],
            "reviewRules": info["reviewRules"], "shortcuts": shortcuts(bp, keep),
            "proposal": {"layers": {name: "keep" for name in bp.layer_folders},
                         "buildOrder": proposed_build_order(bp)},
            "note": "Behavior without a test or golden file cannot be verified mechanically in the rebuild."}
