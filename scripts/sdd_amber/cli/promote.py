"""``rules promote``: run the tests, set passing ``planned`` rules to ``implemented`` (section 8.4, api-27..api-30)."""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from sdd_amber.blueprint import spec
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.cli.registry import CommandError
from sdd_amber.platform.procs import run_command
from sdd_amber.platform.testresults import PASS, run_tests


class PromoteResult:
    def __init__(self) -> None:
        self.promoted = []        # type: List[str]
        self.renewed = []         # type: List[str]   # built review rules with new evidence
        self.not_promoted = []    # type: List[Dict[str, str]]
        self.mode = None          # type: Optional[str]
        self.unverified = None    # type: Optional[str]
        self.changed = []         # type: List[str]


def select_rules(bp: Blueprint, rule_ids: List[str], area: Optional[str], all_planned: bool) -> List[spec.Entry]:
    entries = bp.entry_map()
    selected = []  # type: List[spec.Entry]
    if rule_ids:
        for rule_id in rule_ids:
            if rule_id not in entries:
                raise CommandError("unknown-rule", "no rule or fixed requirement %s" % rule_id, "rule:" + rule_id,
                                   exit_code=1)
            selected.append(entries[rule_id])
    if area:
        item = bp.specs.get(area)
        if item is None:
            raise CommandError("unknown-area", "no area or layer %s" % area, "area:" + area, exit_code=1)
        selected += [e for e in item.entries if e.status == "planned"]
    if all_planned:
        selected += [e for e in bp.all_entries() if e.status == "planned"]
    unique = []  # type: List[spec.Entry]
    seen = set()
    for entry in selected:
        if entry.id not in seen:
            seen.add(entry.id)
            unique.append(entry)
    return unique


def promote(bp: Blueprint, selected: List[spec.Entry], reviewed: bool,
            runner: Callable[..., Any] = run_command,
            evidence: Optional[Dict[str, List[Dict[str, Any]]]] = None) -> PromoteResult:
    """``evidence``: rule -> places (api-81). A review rule needs one; for a built rule it renews the evidence."""
    result = PromoteResult()
    places = evidence or {}
    candidates = []  # type: List[spec.Entry]
    for entry in selected:
        if entry.status in ("implemented", "shortcut") and reviewed and places.get(entry.id):
            result.renewed.append(entry.id)
        elif entry.status != "planned":
            result.not_promoted.append({"rule": entry.id, "reason": "status is %s, not planned" % entry.status})
        else:
            candidates.append(entry)
    needs_tests = [e for e in candidates if e.verify == "test"]
    run = None
    if needs_tests:
        run = run_tests(bp.root, bp.config, runner=runner)
        result.mode = run.mode
        result.unverified = run.unverified
    ok = []  # type: List[spec.Entry]
    for entry in candidates:
        if entry.verify == "review":
            if reviewed and places.get(entry.id):
                ok.append(entry)
            elif reviewed:
                result.not_promoted.append({"rule": entry.id, "reason": "name the place that shows it: "
                                            "--evidence <file>:<line>[-<line>]"})
            else:
                result.not_promoted.append({"rule": entry.id, "reason": "verified by review: promote with --reviewed"})
            continue
        if run is None or run.unverified:
            result.not_promoted.append({"rule": entry.id, "reason": "unverified: %s" % (
                run.unverified if run else "tests not run")})
            continue
        outcome = run.outcome(entry.id)
        if outcome.state == PASS:
            ok.append(entry)
        else:
            reason = "no tagged test" if outcome.state == "untested" else (outcome.reason or "tagged test failed")
            result.not_promoted.append({"rule": entry.id, "reason": reason})
    from sdd_amber.platform import locking
    with locking.hold(bp.root):  # the tests ran without the lock; the rows are rewritten with it (D00119)
        _write_promoted(bp, ok, result)
        from sdd_amber.audit import evidence as evidence_mod
        confirmed = {r: {"verdict": "met", "places": places[r]} for r in result.promoted + result.renewed if places.get(r)}
        result.changed += evidence_mod.record_rules(bp.root, confirmed, bp.entry_map())
    return result


def _write_promoted(bp: Blueprint, ok: List[spec.Entry], result: PromoteResult) -> None:
    from pathlib import Path
    fresh = Blueprint(bp.root).entry_map()  # the spec may have changed while the tests ran
    edits = {}  # type: Dict[str, Dict[int, Dict[int, str]]]
    for entry in ok:
        entry = fresh.get(entry.id)
        if entry is None or entry.status != "planned":
            continue
        item = bp.specs[entry.spec_id]
        edits.setdefault(str(item.path), {})[entry.line] = {2: "implemented", 3: "unreleased"}
        result.promoted.append(entry.id)
    for path_text, rows in edits.items():
        spec.rewrite_rows(Path(path_text), rows)
        result.changed.append(bp.rel(Path(path_text)))
