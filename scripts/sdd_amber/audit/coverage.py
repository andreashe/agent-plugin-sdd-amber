"""``audit coverage`` (api-78, api-79): is every requirement of a feature built and proven?

By default only the events that bring rules into the next release count (a rule with ``Since: unreleased``), so old gaps
do not matter for new work. A rule that was replaced counts through its replacement, as in :mod:`sdd_amber.audit.status`.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

from sdd_amber.audit import evidence
from sdd_amber.audit.status import BUILT
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.platform.testresults import PASS, TestRun, scan_tags

FEATURE_KINDS = ("feature", "feature-change")


def required_for_release(config: Dict[str, Any]) -> bool:
    section = config.get("release") if isinstance(config.get("release"), dict) else {}
    return section.get("requireCoverage", True) is not False


def live_rules(entries: Dict[str, Any], decisions: Dict[str, Any], rule_id: str,
               seen: Optional[Set[str]] = None) -> List[str]:
    """The rule itself, or the live rules that replaced it; empty when it was dropped."""
    entry = entries.get(rule_id)
    if entry is None:
        return []
    if entry.status != "removed":
        return [rule_id]
    seen = seen if seen is not None else set()
    seen.add(rule_id)
    found = []  # type: List[str]
    for decision_id in entry.decisions:
        for other in getattr(decisions.get(decision_id), "rules", []) or []:
            if other in entries and other not in seen:
                found += [r for r in live_rules(entries, decisions, other, seen) if r not in found]
    return found


class Checker:
    """What speaks against a rule being proven."""

    def __init__(self, bp: Blueprint, run: Optional[TestRun] = None) -> None:
        self.bp = bp
        self.entries = bp.entry_map()
        self.decisions = bp.decision_map()
        self.evidence = evidence.load(bp.root)
        self.run = run
        self.paths = [p for p in bp.config.get("testPaths") or [] if isinstance(p, str)]
        try:
            self.tags = scan_tags(bp.root, self.paths, bp.config.get("testRuleTagPattern"))
        except ValueError:
            self.tags = {}
        self._cache = {}  # type: Dict[str, Optional[str]]

    def gap(self, rule_id: str) -> Optional[str]:
        if rule_id not in self._cache:
            self._cache[rule_id] = self._gap(rule_id)
        return self._cache[rule_id]

    def _gap(self, rule_id: str) -> Optional[str]:
        entry = self.entries[rule_id]
        if entry.status not in BUILT:
            return "not built, or built without proof (status %s)" % entry.status
        item = self.evidence["rules"].get(rule_id) or {}
        if item.get("verdict") == "not-met":
            return "the reviewer says it is not met"
        if item.get("weakTest"):
            return "its tests do not notice changes of the code"
        if entry.verify == "review":
            if item.get("verdict") != "met":
                return "reviewed without a named place"
            return "the reviewed place changed since" if evidence.outdated(self.bp.root, item) else None
        if self.paths and rule_id not in self.tags:
            return "no tagged test"
        if self.run is not None and self.run.outcome(rule_id).state != PASS:
            return "its test does not pass"
        return None


def build(bp: Blueprint, everything: bool = False, feature: Optional[str] = None,
          run: Optional[TestRun] = None) -> Dict[str, Any]:
    checker = Checker(bp, run)
    accepted = checker.evidence["accepted"]
    features = []
    counts = {"proven": 0, "open": 0, "accepted": 0, "dropped": 0}
    for event in sorted(bp.events, key=lambda e: e.effective_id or ""):
        if event.kind not in FEATURE_KINDS or not event.effective_id:
            continue
        if feature is not None:
            if event.effective_id != feature and feature not in event.relates:
                continue
        elif not everything and not any(
                checker.entries[r].status in BUILT and checker.entries[r].since == "unreleased"
                for r in event.rules if r in checker.entries):
            continue
        rows = []
        for requirement in event.reqs:
            rules = []  # type: List[str]
            for rule_id in requirement.rules:
                rules += [r for r in live_rules(checker.entries, checker.decisions, rule_id) if r not in rules]
            gaps = [{"rule": r, "reason": checker.gap(r)} for r in rules if checker.gap(r)]
            if requirement.rules and not rules:
                state = "dropped"
            elif not gaps:
                state = "proven"
            else:
                state = "accepted" if requirement.id in accepted else "open"
            counts[state] += 1
            rows.append({"id": requirement.id, "state": state, "rules": rules, "gaps": gaps})
        features.append({"event": event.effective_id, "title": event.title, "requirements": rows})
    return {"scope": "feature" if feature else "all" if everything else "release", "testsRun": bool(run and run.executed),
            "features": features, "summary": counts, "complete": counts["open"] == 0}


def open_requirements(document: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [dict(row, event=item["event"]) for item in document["features"] for row in item["requirements"]
            if row["state"] == "open"]


def gap_line(row: Dict[str, Any]) -> str:
    shown = ["%s: %s" % (gap["rule"], gap["reason"]) for gap in row["gaps"][:5]]
    if len(row["gaps"]) > 5:
        shown.append("%d more" % (len(row["gaps"]) - 5))
    return "%s - %s" % (row["id"], "; ".join(shown))
