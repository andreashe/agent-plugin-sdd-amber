"""Computed status of rules, requirements and features (section 3.14.1). Status is never stored in events."""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Set

from sdd_amber.blueprint import audit as audit_parse
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.blueprint.spec import Entry

BUILT = ("implemented", "shortcut")


def effective_statuses(entries: Dict[str, Entry], decision_map: Dict[str, object], rule_id: str,
                       _seen: Optional[Set[str]] = None) -> List[str]:
    """Statuses a rule counts as. A rule that was replaced counts through its replacement: the other rules named
    by the decision that removed it. A removed rule without replacement counts as ``removed``."""
    entry = entries.get(rule_id)
    if entry is None:
        return ["removed"]
    if entry.status != "removed":
        return [entry.status]
    seen = _seen if _seen is not None else set()
    seen.add(rule_id)
    found = []  # type: List[str]
    for decision_id in entry.decisions:
        decision = decision_map.get(decision_id)
        for other in getattr(decision, "rules", []) or []:
            if other != rule_id and other in entries and other not in seen:
                found += [s for s in effective_statuses(entries, decision_map, other, seen) if s != "removed"]
    return found or ["removed"]


def status_of(statuses: Iterable[str]) -> str:
    return audit_parse.feature_status(list(statuses))


def requirement_status(entries: Dict[str, Entry], decision_map: Dict[str, object],
                       requirement: audit_parse.EventRequirement) -> str:
    """``done``, ``partial``, ``planned``, ``dropped`` or ``covered`` (every rule existed before and is built).

    A requirement without rules (out of scope) needs nothing to be built and counts as ``done``."""
    if not requirement.rules:
        return "done"
    statuses = []  # type: List[str]
    for rule_id in requirement.rules:
        statuses += effective_statuses(entries, decision_map, rule_id)
    result = status_of(statuses)
    if result.startswith("done"):
        if set(requirement.rules) <= set(requirement.covered):
            return "covered"
        return "done"
    return result


class FeatureView:
    """A ``feature`` event with the ``feature-change`` events that relate to it (directly or through a chain)."""

    def __init__(self, event: audit_parse.Event) -> None:
        self.event = event
        self.changes = []        # type: List[audit_parse.Event]
        self.rule_ids = []       # type: List[str]
        self.requirements = []   # type: List[audit_parse.EventRequirement]
        self.decisions = []      # type: List[str]

    @property
    def events(self) -> List[audit_parse.Event]:
        return [self.event] + self.changes


def _roots(events: Dict[str, audit_parse.Event], event: audit_parse.Event, seen: Optional[Set[str]] = None
           ) -> List[str]:
    """IDs of the ``feature`` events a change event relates to, following chains of changes."""
    seen = seen if seen is not None else set()
    found = []  # type: List[str]
    for related in event.relates:
        target = events.get(related)
        if target is None or related in seen:
            continue
        seen.add(related)
        if target.kind == "feature":
            found.append(related)
        elif target.kind == "feature-change":
            found += _roots(events, target, seen)
    return found


def feature_views(bp: Blueprint) -> List[FeatureView]:
    """Features in event order with their rule sets: the rules of the event, of every change event relating to
    it (in event order) and the rules requirements are marked ``already covered`` with."""
    events = {e.effective_id: e for e in bp.events if e.effective_id}
    ordered = sorted(events.values(), key=lambda e: e.effective_id)
    views = {e.effective_id: FeatureView(e) for e in ordered if e.kind == "feature"}
    for event in ordered:
        if event.kind == "feature-change":
            for root in dict.fromkeys(_roots(events, event)):
                views[root].changes.append(event)
    result = []
    for event_id in sorted(views):
        view = views[event_id]
        for member in view.events:
            ids = list(member.rules)
            for requirement in member.reqs:
                ids += [r for r in requirement.rules]
            for rule_id in ids:
                if rule_id not in view.rule_ids:
                    view.rule_ids.append(rule_id)
            view.requirements += member.reqs
            view.decisions += [d for d in member.decisions if d not in view.decisions]
        view.decisions.sort()
        result.append(view)
    return result


def mentioned_rules(bp: Blueprint) -> Set[str]:
    """Rules named by any event: in its header or in a requirement row."""
    found = set()  # type: Set[str]
    for event in bp.events:
        found.update(event.rules)
        for requirement in event.reqs:
            found.update(requirement.rules)
    return found


def rules_without_origin(bp: Blueprint) -> List[str]:
    """Non-removed rules in ``behavior/`` that no event mentions."""
    mentioned = mentioned_rules(bp)
    found = []  # type: List[str]
    for area in bp.area_folders:
        item = bp.specs.get(area)
        if item is not None:
            found += [e.id for e in item.entries if e.status != "removed" and e.id not in mentioned]
    return found


def feature_status_of(bp: Blueprint, view: FeatureView, entries: Optional[Dict[str, Entry]] = None,
                      decision_map: Optional[Dict[str, object]] = None) -> str:
    entries = entries if entries is not None else bp.entry_map()
    decision_map = decision_map if decision_map is not None else bp.decision_map()
    statuses = []  # type: List[str]
    for rule_id in view.rule_ids:
        if rule_id in entries:
            statuses += effective_statuses(entries, decision_map, rule_id)
    return status_of(statuses)
