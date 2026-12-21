"""``audit/index.json`` and ``audit/index.md`` (section 3.14.1), the index step ``audit``.

The index is deterministic: no timestamps, everything sorted by ID, so it can be committed and compared.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber.audit import status as audit_status
from sdd_amber.blueprint import audit as audit_parse, index as index_mod, mdtable
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.blueprint.spec import DASH
from sdd_amber.machine import jsonio
from sdd_amber.platform.fsio import atomic_write_text

JSON_PATH = ".amber/audit/index.json"
MD_PATH = ".amber/audit/index.md"
_VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)")
_TRIGGER = re.compile(r"\bT[1-5]\b")
_PASSES = re.compile(r"(?im)^\s*passes agreed:\s*(yes|no|true|false)\b")
_BASIS = re.compile(r"\((stated|derived|not stated)(?:,[^)]*)?\)\s*$")


def _rationale_map(bp: Blueprint) -> Dict[str, str]:
    found = {}  # type: Dict[str, str]
    for item in bp.specs.values():
        for entry in item.rationale:
            for rule_id in entry.rules:
                if rule_id not in found or (found[rule_id] == "" and entry.reason):
                    found[rule_id] = entry.reason
    return found


def event_sources(event: audit_parse.Event) -> List[str]:
    """Paths (relative to the blueprint root) of the inbox notes an event names in ``Source``."""
    result = []  # type: List[str]
    for part in event.header.get("Source", "").split(","):
        part = part.strip()
        if part.startswith("inbox:") and len(part) > 6:
            result.append(".amber/inbox/" + part[6:].strip())
    return result


def business_reason(event: audit_parse.Event) -> Dict[str, str]:
    body = " ".join(event.bodies.get("Business reason", "").split())
    found = _BASIS.search(body)
    if found:
        return {"text": body[:found.start()].strip(), "basis": found.group(1)}
    if not body or body.lower().startswith("not stated"):
        return {"text": "", "basis": "not stated"}
    return {"text": body, "basis": "stated"}


def _release(rules: List[Dict[str, Any]]) -> Optional[str]:
    live = [r for r in rules if r["status"] != "removed"]
    if not live:
        return None
    versions = []  # type: List[Tuple[Tuple[int, int, int], str]]
    for rule in live:
        found = _VERSION.match(rule["since"])
        if not found:
            return None
        versions.append((tuple(int(g) for g in found.groups()), rule["since"]))  # type: ignore[arg-type]
    return max(versions)[1]


def _feature_entry(bp: Blueprint, view: audit_status.FeatureView, entries, decision_map, rationale
                   ) -> Dict[str, Any]:
    event = view.event
    sources = []  # type: List[str]
    per_event = {}  # type: Dict[str, List[int]]
    for member in view.events:
        indexes = []
        for path in event_sources(member):
            if path not in sources:
                sources.append(path)
            indexes.append(sources.index(path))
        per_event[member.effective_id] = indexes
    requirements = []  # type: List[Dict[str, Any]]
    by_rule = {}  # type: Dict[str, List[str]]
    for member in view.events:
        for item in member.reqs:
            origin = None  # type: Optional[Dict[str, Any]]
            indexes = per_event[member.effective_id]
            if item.lines and indexes:
                position = 0
                if item.source_file:
                    for offset, path in enumerate(event_sources(member)):
                        if path.rsplit("/", 1)[-1] == item.source_file:
                            position = offset
                origin = {"source": indexes[min(position, len(indexes) - 1)], "lines": item.lines}
            row = {"id": item.id, "text": item.text, "reason": item.reason, "from": origin, "rules": item.rules}  # type: Dict[str, Any]
            if item.covered:
                row["covered"] = item.covered
            row["status"] = audit_status.requirement_status(entries, decision_map, item)
            row["anchor"] = item.id
            requirements.append(row)
            for rule_id in item.rules:
                by_rule.setdefault(rule_id, []).append(item.id)
    rules = []  # type: List[Dict[str, Any]]
    for rule_id in view.rule_ids:
        entry = entries.get(rule_id)
        if entry is None:
            continue
        rules.append({"id": rule_id, "status": entry.status, "since": entry.since, "verify": entry.verify,
                      "spec": bp.rel(bp.specs[entry.spec_id].path), "anchor": rule_id,
                      "requirements": by_rule.get(rule_id, []), "rationale": rationale.get(rule_id) or None})
    counts = {"implemented": 0, "shortcut": 0, "planned": 0, "removed": 0, "reviewOnly": 0}
    for rule in rules:
        counts[rule["status"]] = counts.get(rule["status"], 0) + 1
        if rule["status"] != "removed" and rule["verify"] == "review":
            counts["reviewOnly"] += 1
    return {
        "event": event.effective_id, "title": event.title, "date": event.date,
        "source": event.header.get("Source", ""), "path": bp.rel(event.path),
        "summary": " ".join(event.bodies.get("Summary", "").split()),
        "businessReason": business_reason(event), "sources": [{"path": p} for p in sources],
        "status": audit_status.feature_status_of(bp, view, entries, decision_map),
        "changes": [c.effective_id for c in view.changes], "requirements": requirements, "rules": rules,
        "counts": counts, "decisions": view.decisions, "releasedIn": _release(rules)}


def _architecture_entry(bp: Blueprint, event: audit_parse.Event) -> Dict[str, Any]:
    question = event.bodies.get("Question", "")
    trigger = _TRIGGER.search(question)
    variants = []  # type: List[Dict[str, Any]]
    winner = None  # type: Optional[str]
    lines = event.bodies.get("Result", "").split("\n")
    table = mdtable.find_table(lines, 0, len(lines))
    for _, cells in (table[2] if table else []):
        if len(cells) < 4 or cells[0].strip() == DASH:
            continue  # a prescribed technology has no variants
        label = cells[0]
        marked = "winner" in label.lower()
        key = re.sub(r"\s*\(winner\)|\*", "", label, flags=re.I).strip()
        try:
            score = float(cells[2])  # type: Optional[float]
        except ValueError:
            score = None
        variants.append({"id": key, "title": cells[1], "score": score,
                         "excluded": cells[3].strip().lower() in ("yes", "true", "excluded")})
        if marked:
            winner = key
    comparison = event.comparison
    if winner is None and comparison:
        for item in bp.comparisons:
            if item.id == comparison and item.winner:
                winner = item.winner
    passes = _PASSES.search(event.bodies.get("Why", "")) or _PASSES.search(event.bodies.get("Result", ""))
    return {"event": event.effective_id, "title": event.title, "date": event.date,
            "trigger": trigger.group(0) if trigger else ("user" if comparison else "prescribed"),
            "comparison": comparison,
            "result": ".amber/layers/tech/comparisons/%s/result.md" % comparison if comparison else None,
            "decision": event.decisions[0] if event.decisions else None, "winner": winner, "variants": variants,
            "passesAgreed": (passes.group(1).lower() in ("yes", "true")) if passes else None,
            "path": bp.rel(event.path)}


def build_index(bp: Blueprint, feature: Optional[str] = None, open_only: bool = False) -> Dict[str, Any]:
    """The audit index document. ``feature`` / ``open_only`` filter the ``features`` list (``summary`` stays whole)."""
    entries = bp.entry_map()
    decision_map = bp.decision_map()
    rationale = _rationale_map(bp)
    features = [_feature_entry(bp, view, entries, decision_map, rationale) for view in audit_status.feature_views(bp)]
    ordered = sorted((e for e in bp.events if e.effective_id), key=lambda e: e.effective_id)
    architecture = [_architecture_entry(bp, e) for e in ordered if e.kind == "architecture"]
    baselines = [{"event": e.effective_id, "rules": len(e.rules), "path": bp.rel(e.path)}
                 for e in ordered if e.kind == "baseline"]
    rebuilds = [{"event": e.effective_id, "path": bp.rel(e.path)} for e in ordered if e.kind == "rebuild"]
    summary = {"features": len(features), "done": 0, "partial": 0, "planned": 0, "dropped": 0,
               "architectureDecisions": len(architecture)}
    for item in features:
        key = "done" if item["status"].startswith("done") else item["status"]
        summary[key] += 1
    shown = features
    if feature:
        shown = [f for f in shown if f["event"] == feature]
    if open_only:
        shown = [f for f in shown if not f["status"].startswith("done") and f["status"] != "dropped"]
    return jsonio.document("audit-index", {
        "blueprintRoot": ".", "features": shown, "architecture": architecture, "baselines": baselines,
        "rebuilds": rebuilds, "rulesWithoutOrigin": audit_status.rules_without_origin(bp), "summary": summary})


def render_markdown(document: Dict[str, Any]) -> str:
    out = ["# Audit index", "", "<!-- generated by sdd-amber index; do not edit -->", "",
           "## Features", "", "| Event | Feature | Date | Status | Requirements | Rules |", "|---|---|---|---|---|---|"]
    for item in document["features"]:
        done = len([r for r in item["requirements"] if r["status"] in ("done", "covered")])
        out.append("| %s | %s | %s | %s | %d of %d done | %d |" % (
            item["event"], mdtable.escape(item["title"]), item["date"], item["status"], done,
            len(item["requirements"]), len(item["rules"])))
    out += ["", "## Architecture decisions", "", "| Event | Topic | Trigger | Winner | Score | Decision |",
            "|---|---|---|---|---|---|"]
    for item in document["architecture"]:
        score = DASH
        for variant in item["variants"]:
            if variant["id"] == item["winner"] and variant["score"] is not None:
                score = "%g" % variant["score"]
        out.append("| %s | %s | %s | %s | %s | %s |" % (
            item["event"], mdtable.escape(item["title"]), item["trigger"], item["winner"] or DASH, score,
            item["decision"] or DASH))
    out += ["", "## Baselines", "", "| Event | Rules |", "|---|---|"]
    out += ["| %s | %d |" % (item["event"], item["rules"]) for item in document["baselines"]]
    out += ["", "## Rebuilds", "", "| Event |", "|---|"]
    out += ["| %s |" % item["event"] for item in document["rebuilds"]]
    out += ["", "Rules without origin (no event mentions them): %d" % len(document["rulesWithoutOrigin"]), ""]
    return "\n".join(out)


def step_audit(bp: Blueprint) -> Dict[str, str]:
    document = build_index(bp)
    return {JSON_PATH: jsonio.dumps(document), MD_PATH: render_markdown(document)}


def write_index(bp: Blueprint) -> List[str]:
    """Write the two index files when their content changed. Returns the changed paths."""
    fresh = Blueprint(bp.root)
    changed = []  # type: List[str]
    for target, text in step_audit(fresh).items():
        path = fresh.root / target
        if path.is_file() and path.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n") == text:
            continue
        atomic_write_text(path, text)
        changed.append(target)
    return changed


index_mod.register_step("audit", step_audit)
