"""``export``: the whole blueprint as one document, with every reference link in both directions (section 8.6).

Link types come in pairs (the second name is the reverse direction):

=====================================  ===========================================================
``has-rule`` / ``rule-of``             area or layer -> rule or fixed requirement
``decided-by`` / ``decides``           rule -> decision that it names; comparison -> its decision
``supersedes`` / ``superseded-by``     decision -> decision
``explained-by`` / ``explains``        rule -> its rationale entry
``derives-rule`` / ``derived-from``    event -> rule
``has-requirement`` / ``requirement-of``  event -> requirement
``implemented-by`` / ``implements``    requirement -> rule
``relates-to`` / ``related-from``      event -> earlier event
``records-decision`` / ``recorded-in`` event -> decision
``uses-comparison`` / ``compared-in``  event -> comparison
``asked-about`` / ``has-question``     question -> area or layer
=====================================  ===========================================================
"""
from __future__ import annotations

from typing import Any, Dict, List, Set, Tuple

from sdd_amber.audit import status as audit_status
from sdd_amber.blueprint import config as cfg
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.inbox import status as inbox_status
from sdd_amber.machine import get as get_mod, jsonio

PAIRS = {"has-rule": "rule-of", "decided-by": "decides", "supersedes": "superseded-by", "explained-by": "explains",
         "derives-rule": "derived-from", "has-requirement": "requirement-of", "implemented-by": "implements",
         "relates-to": "related-from", "records-decision": "recorded-in", "uses-comparison": "compared-in",
         "asked-about": "has-question"}


class _Links:
    def __init__(self) -> None:
        self.seen = set()  # type: Set[Tuple[str, str, str]]
        self.items = []    # type: List[Dict[str, str]]

    def add(self, source: str, kind: str, target: str) -> None:
        """Add the link and its reverse."""
        for a, t, b in ((source, kind, target), (target, PAIRS[kind], source)):
            key = (a, b, t)
            if key not in self.seen:
                self.seen.add(key)
                self.items.append({"from": a, "to": b, "type": t})


def build(bp: Blueprint) -> Dict[str, Any]:
    links = get_mod.Links(bp)
    entries, decision_map = bp.entry_map(), bp.decision_map()
    statuses = {v.event.effective_id: audit_status.feature_status_of(bp, v, entries, decision_map)
                for v in audit_status.feature_views(bp)}
    area_items, layer_items, rule_items, rationale_items = [], [], [], []  # type: List[Any]
    out_links = _Links()
    for name in bp.area_folders:
        area_items.append(get_mod.area_item(bp, "area", name))
    for name in bp.layer_folders:
        layer_items.append(get_mod.area_item(bp, "layer", name))
    for spec_id, spec in bp.specs.items():
        owner = "%s:%s" % ("area" if spec_id in bp.area_folders else "layer", spec_id)
        for entry in spec.entries:
            rule_items.append(get_mod.rule_item(bp, entry.id, links))
            out_links.add(owner, "has-rule", "rule:" + entry.id)
            for decision_id in entry.decisions if not entry.fixed else []:
                if decision_id in decision_map:
                    out_links.add("rule:" + entry.id, "decided-by", "decision:" + decision_id)
        seen_entries = set()
        for why in spec.rationale:
            for rule_id in why.rules:
                if rule_id in seen_entries:
                    continue
                seen_entries.add(rule_id)
                rationale_items.append(get_mod.rationale_item(bp, rule_id))
                out_links.add("rule:" + rule_id, "explained-by", "rationale:" + rule_id)
    decision_items = []
    for found in sorted(bp.decisions, key=lambda d: d.effective_id):
        if not found.effective_id:
            continue
        decision_items.append(get_mod.decision_item(bp, found.effective_id))
        for older in found.supersedes:
            out_links.add("decision:" + found.effective_id, "supersedes", "decision:" + older)
        for rule_id in found.rules:
            if rule_id in entries and found.effective_id not in entries[rule_id].decisions:
                out_links.add("rule:" + rule_id, "decided-by", "decision:" + found.effective_id)
    event_items, requirement_items = [], []
    for event in sorted(bp.events, key=lambda e: e.effective_id):
        if not event.effective_id:
            continue
        ref = "event:" + event.effective_id
        event_items.append(get_mod.event_item(bp, event.effective_id, statuses))
        for rule_id in event.rules:
            if rule_id in entries:
                out_links.add(ref, "derives-rule", "rule:" + rule_id)
        for decision_id in event.decisions:
            if decision_id in decision_map:
                out_links.add(ref, "records-decision", "decision:" + decision_id)
        for related in event.relates:
            out_links.add(ref, "relates-to", "event:" + related)
        if event.comparison:
            out_links.add(ref, "uses-comparison", "comparison:" + event.comparison)
        for item in event.reqs:
            requirement_items.append(get_mod.requirement_item(bp, item.id))
            out_links.add(ref, "has-requirement", "req:" + item.id)
            for rule_id in item.rules:
                if rule_id in entries:
                    out_links.add("req:" + item.id, "implemented-by", "rule:" + rule_id)
    question_items = []
    for question in inbox_status.numbered_questions(bp):
        question_items.append(get_mod.question_item(bp, question.id))
        for kind in ("area", "layer"):
            if (bp.behavior_dir if kind == "area" else bp.layers_dir).joinpath(question.area).is_dir():
                out_links.add("question:" + question.id, "asked-about", "%s:%s" % (kind, question.area))
    comparison_items = []
    for found in bp.comparisons:
        comparison_items.append(get_mod.comparison_item(bp, found.id))
        if found.decision and found.decision in decision_map:
            out_links.add("comparison:" + found.id, "decided-by", "decision:" + found.decision)
    return jsonio.document("export", {
        "generatedAt": jsonio.now_iso(),
        "blueprint": {"root": str(bp.root), "formatVersion": cfg.format_version(bp.config) or 0,
                      "projectVersion": str(bp.config.get("projectVersion", "0.0.0"))},
        "areas": [i.entry() for i in area_items], "layers": [i.entry() for i in layer_items],
        "rules": [i.entry() for i in rule_items], "rationale": [i.entry() for i in rationale_items],
        "decisions": [i.entry() for i in decision_items], "events": [i.entry() for i in event_items],
        "requirements": [i.entry() for i in requirement_items], "questions": [i.entry() for i in question_items],
        "comparisons": [i.entry() for i in comparison_items], "links": out_links.items})
