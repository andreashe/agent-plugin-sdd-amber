"""``get <ref>``: resolve any reference of section 8.6 to ``{ref, path, line, anchor, kind, data}``.

The builders return :class:`Item` objects; ``export`` (see :mod:`.export`) reuses them.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber.audit import index as audit_index, status as audit_status
from sdd_amber.blueprint import audit as audit_parse, golden, inbox as inbox_parse
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.blueprint.spec import DASH, Entry
from sdd_amber.machine import jsonio, refs
from sdd_amber.platform.fsio import read_text_lf

FINDING_HEAD = re.compile(r"^### (F-[a-z0-9-]+-\d+): ?(.*)$")
KIND_NAME = {"req": "requirement"}


class GetError(Exception):
    """An unknown or unreadable reference (exit code 1)."""

    def __init__(self, code: str, message: str, ref: Optional[str] = None) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.ref = ref


class Item:
    def __init__(self, ref: str, kind: str, path: Optional[str], line: Optional[int], anchor: Optional[str],
                 data: Dict[str, Any]) -> None:
        self.ref, self.kind, self.path, self.line, self.anchor, self.data = ref, kind, path, line, anchor, data

    def reference(self) -> Dict[str, Any]:
        """The reference object ``{ref, path?, line?, anchor?}``."""
        return refs.ref_object(self.ref, self.path, self.line, self.anchor)

    def entry(self) -> Dict[str, Any]:
        """The form used inside ``export``: reference object plus ``data``."""
        result = self.reference()
        result["data"] = self.data
        return result

    def document(self) -> Dict[str, Any]:
        return jsonio.document("get", {"ref": self.ref, "path": self.path, "line": self.line, "anchor": self.anchor,
                                       "kind": KIND_NAME.get(self.kind, self.kind), "data": self.data})


class Links:
    """Reverse lookups over the audit events, built once per command."""

    def __init__(self, bp: Blueprint) -> None:
        self.requirements_of_rule = {}  # type: Dict[str, List[str]]
        self.events_of_rule = {}        # type: Dict[str, List[str]]
        self.requirement_event = {}     # type: Dict[str, str]
        for event in sorted(bp.events, key=lambda e: e.effective_id):
            for rule_id in event.rules:
                self.events_of_rule.setdefault(rule_id, []).append(event.effective_id)
            for item in event.reqs:
                self.requirement_event[item.id] = event.effective_id
                for rule_id in item.rules:
                    self.requirements_of_rule.setdefault(rule_id, []).append(item.id)
                    if event.effective_id not in self.events_of_rule.setdefault(rule_id, []):
                        self.events_of_rule[rule_id].append(event.effective_id)


# --- builders -------------------------------------------------------------------------------------------

def _spec_item_kind(bp: Blueprint, name: str) -> Optional[str]:
    if (bp.behavior_dir / name).is_dir():
        return "area"
    if (bp.layers_dir / name).is_dir():
        return "layer"
    return None


def area_item(bp: Blueprint, kind: str, name: str) -> Item:
    found = _spec_item_kind(bp, name)
    if found != kind:
        raise GetError("unknown-ref", "no %s named %s" % (kind, name), "%s:%s" % (kind, name))
    spec = bp.specs.get(name)
    row = next((r for r in bp.overview.rows if r.area == name), None)
    counts = {"planned": 0, "implemented": 0, "shortcut": 0, "removed": 0}
    rule_refs = []  # type: List[str]
    if spec is not None:
        for entry in spec.entries:
            counts[entry.status] = counts.get(entry.status, 0) + 1
            rule_refs.append("rule:" + entry.id)
    decisions = ["decision:" + d.effective_id for d in bp.decisions if d.owner == name and d.effective_id]
    from sdd_amber.blueprint import spec as spec_mod
    data = {"id": name, "kind": kind, "title": spec.title if spec else name,
            "description": row.description if row else (spec_mod.purpose_sentence(spec) if spec and spec.purpose else None),
            "keywords": [k.strip() for k in row.keywords.split(",") if k.strip()] if row else [],
            "purpose": spec.purpose if spec else None, "rules": rule_refs, "counts": counts,
            "decisions": decisions}
    path = bp.rel(spec.path) if spec else None
    return Item("%s:%s" % (kind, name), kind, path, 1 if spec else None, name, data)


def _rationale_for(bp: Blueprint, rule_id: str):
    for item in bp.specs.values():
        for entry in item.rationale:
            if rule_id in entry.rules:
                return item, entry
    return None, None


def rule_item(bp: Blueprint, rule_id: str, links: Links) -> Item:
    entry = bp.entry_map().get(rule_id)
    if entry is None:
        raise GetError("unknown-ref", "no rule %s" % rule_id, "rule:" + rule_id)
    owner = bp.specs[entry.spec_id]
    _, why = _rationale_for(bp, rule_id)
    data = {"id": rule_id, "fixed": entry.fixed, "area": entry.spec_id, "text": entry.text, "struck": entry.struck,
            "status": entry.status, "since": entry.since, "verify": entry.verify,
            "decisions": entry.decisions if not entry.fixed else [],
            "source": entry.source if entry.fixed else None,
            "rationale": ({"reason": why.reason, "basis": why.basis, "origin": why.origin} if why else None),
            "requirements": links.requirements_of_rule.get(rule_id, []),
            "events": links.events_of_rule.get(rule_id, [])}
    return Item("rule:" + rule_id, "rule", bp.rel(owner.path), entry.line, rule_id, data)


def rationale_item(bp: Blueprint, rule_id: str) -> Item:
    spec, why = _rationale_for(bp, rule_id)
    if why is None:
        raise GetError("unknown-ref", "no rationale entry covers %s" % rule_id, "rationale:" + rule_id)
    data = {"rules": why.rules, "reason": why.reason, "basis": why.basis, "origin": why.origin, "struck": why.struck,
            "area": why.spec_id}
    return Item("rationale:" + rule_id, "rationale", bp.rel(spec.path), why.line, rule_id, data)


def decision_data(bp: Blueprint, decision) -> Dict[str, Any]:
    return {"id": decision.effective_id, "title": decision.title, "owner": decision.owner, "status": decision.status,
            "date": decision.date, "version": decision.version, "origin": decision.origin,
            "supersedes": decision.supersedes, "supersededBy": decision.superseded_by, "rules": decision.rules,
            "sections": decision.sections}


def decision_item(bp: Blueprint, decision_id: str) -> Item:
    found = bp.decision_map().get(decision_id)
    if found is None:
        raise GetError("unknown-ref", "no decision %s" % decision_id, "decision:" + decision_id)
    return Item("decision:" + decision_id, "decision", bp.rel(found.path), 1, decision_id, decision_data(bp, found))


def requirement_data(bp: Blueprint, event: audit_parse.Event, item: audit_parse.EventRequirement, entries,
                     decision_map) -> Dict[str, Any]:
    return {"id": item.id, "event": event.effective_id, "text": item.text, "reason": item.reason,
            "from": {"file": item.source_file, "lines": item.lines} if item.lines else None,
            "rules": item.rules, "covered": item.covered, "outOfScope": item.out_of_scope,
            "status": audit_status.requirement_status(entries, decision_map, item)}


def event_data(bp: Blueprint, event: audit_parse.Event, status_by_event: Dict[str, str]) -> Dict[str, Any]:
    body = event.bodies
    data = {"id": event.effective_id, "kind": event.kind, "title": event.title, "date": event.date,
            "source": event.header.get("Source", ""), "areas": event.areas, "rules": event.rules,
            "decisions": event.decisions, "comparison": event.comparison, "relates": event.relates,
            "status": status_by_event.get(event.effective_id),
            "summary": body.get("Summary") or body.get("Question"),
            "businessReason": audit_index.business_reason(event) if "Business reason" in body else None,
            "requirements": [item.id for item in event.reqs], "readiness": body.get("Readiness"),
            "assumptions": body.get("Assumptions"), "derivedRules": event.derived,
            "sections": event.sections}
    return data


def _feature_statuses(bp: Blueprint) -> Dict[str, str]:
    entries, decision_map = bp.entry_map(), bp.decision_map()
    return {v.event.effective_id: audit_status.feature_status_of(bp, v, entries, decision_map)
            for v in audit_status.feature_views(bp)}


def event_item(bp: Blueprint, event_id: str, statuses: Optional[Dict[str, str]] = None) -> Item:
    event = next((e for e in bp.events if e.effective_id == event_id), None)
    if event is None:
        raise GetError("unknown-ref", "no event %s" % event_id, "event:" + event_id)
    statuses = statuses if statuses is not None else _feature_statuses(bp)
    return Item("event:" + event_id, "event", bp.rel(event.path), 1, event_id, event_data(bp, event, statuses))


def requirement_item(bp: Blueprint, req_id: str) -> Item:
    entries, decision_map = bp.entry_map(), bp.decision_map()
    for event in bp.events:
        for item in event.reqs:
            if item.id == req_id:
                return Item("req:" + req_id, "req", bp.rel(event.path), item.line, req_id,
                            requirement_data(bp, event, item, entries, decision_map))
    raise GetError("unknown-ref", "no requirement %s" % req_id, "req:" + req_id)


def question_item(bp: Blueprint, question_id: str) -> Item:
    from sdd_amber.inbox import status as inbox_status
    for question in inbox_status.numbered_questions(bp):
        if question.id == question_id:
            data = inbox_status.question_object(bp, question)
            return Item("question:" + question_id, "question", data["source"]["path"], question.line, question_id, data)
    raise GetError("unknown-ref", "no open question %s (answered questions are archived)" % question_id,
                   "question:" + question_id)


def comparison_item(bp: Blueprint, comparison_id: str) -> Item:
    found = next((c for c in bp.comparisons if c.id == comparison_id), None)
    if found is None:
        raise GetError("unknown-ref", "no comparison %s" % comparison_id, "comparison:" + comparison_id)
    names = sorted(p.name for p in found.path.iterdir()) if found.path.is_dir() else []
    data = {"id": found.id, "hasResult": found.has_result, "winner": found.winner, "decision": found.decision,
            "files": names, "events": [e.effective_id for e in bp.events if e.comparison == comparison_id]}
    path = bp.rel(found.path / "result.md") if found.has_result else bp.rel(found.path)
    return Item("comparison:" + comparison_id, "comparison", path, 1 if found.has_result else None, comparison_id, data)


def _inbox_file(bp: Blueprint, name: str) -> Path:
    path = Path(name)
    for candidate in ([bp.root / name] if name.startswith(".amber/") else [bp.inbox_dir / name]):
        if candidate.is_file() and _inside(candidate, bp.inbox_dir):
            return candidate
    raise GetError("unknown-ref", "no inbox file %s" % name, "finding:" + name)


def finding_item(bp: Blueprint, ident: str) -> Item:
    name, anchor = ident.split("#", 1)
    path = _inbox_file(bp, name)
    lines = read_text_lf(path).split("\n")
    for index, line in enumerate(lines):
        head = FINDING_HEAD.match(line)
        if not head or head.group(1) != anchor:
            continue
        fields = {}  # type: Dict[str, str]
        for follower in lines[index + 1:]:
            if follower.startswith("#"):
                break
            field = re.match(r"^- ([A-Za-z ]+): ?(.*)$", follower)
            if field:
                key = field.group(1).strip()
                fields[key[0].lower() + key[1:].replace(" t", "T")] = field.group(2).strip()
        data = {"id": anchor, "title": head.group(2).strip(), "file": bp.rel(path)}
        data.update(fields)
        return Item("finding:" + ident, "finding", bp.rel(path), index + 1, anchor, data)
    raise GetError("unknown-ref", "no finding %s in %s" % (anchor, name), "finding:" + ident)


def golden_item(bp: Blueprint, ident: str) -> Item:
    area, case = ident.split("/", 1)
    folder = bp.behavior_dir / area / "examples" / case
    if not (folder / "case.json").is_file():
        raise GetError("unknown-ref", "no golden case %s" % ident, "golden:" + ident)
    try:
        content = json.loads(read_text_lf(folder / "case.json"))
    except ValueError:
        content = None
    data = {"id": ident, "area": area, "case": content if isinstance(content, dict) else None,
            "problems": golden.check_case(folder), "files": sorted(p.name for p in folder.iterdir())}
    return Item("golden:" + ident, "golden", bp.rel(folder / "case.json"), 1, case, data)


def _inside(path: Path, folder: Path) -> bool:
    try:
        return os.path.commonpath([os.path.realpath(str(path)), os.path.realpath(str(folder))]) == \
            os.path.realpath(str(folder))
    except ValueError:
        return False


def file_item(bp: Blueprint, ident: str) -> Item:
    ref = "file:" + ident
    anchor = None  # type: Optional[str]
    line = None  # type: Optional[int]
    name = ident
    if "#" in name:
        name, anchor = name.split("#", 1)
    else:
        found = re.match(r"^(.*):(\d+)$", name)
        if found:
            name, line = found.group(1), int(found.group(2))
    name = name.replace("\\", "/")
    path = bp.root / name
    if not name or Path(name).is_absolute() or not path.is_file() or not _inside(path, bp.root):
        raise GetError("unknown-ref", "no file %s in the blueprint root" % name, ref)
    text = read_text_lf(path) if path.stat().st_size < 5 * 1024 * 1024 else ""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if anchor is not None:
        pattern = re.compile(r"(?<![\w-])%s(?![\w-])" % re.escape(anchor))
        line = next((i + 1 for i, text_line in enumerate(lines) if pattern.search(text_line)), None)
        if line is None:
            raise GetError("unknown-ref", "no anchor %s in %s" % (anchor, name), ref)
    if line is not None and not 1 <= line <= len(lines):
        raise GetError("unknown-ref", "%s has %d lines; no line %d" % (name, len(lines), line), ref)
    data = {"path": name, "lines": len(lines), "bytes": path.stat().st_size,
            "text": lines[line - 1] if line is not None else None}
    return Item(ref, "file", name, line, anchor, data)


# --- entry point ----------------------------------------------------------------------------------------

def resolve(bp: Blueprint, ref: str) -> Item:
    """Resolve a reference string; raises :class:`GetError` for malformed and unknown references."""
    try:
        kind, ident = refs.parse(ref)
    except refs.RefError as exc:
        raise GetError("bad-ref", str(exc), ref)
    if kind in ("area", "layer"):
        return area_item(bp, kind, ident)
    if kind == "rule":
        return rule_item(bp, ident, Links(bp))
    if kind == "rationale":
        return rationale_item(bp, ident)
    if kind == "decision":
        return decision_item(bp, ident)
    if kind == "event":
        return event_item(bp, ident)
    if kind == "req":
        return requirement_item(bp, ident)
    if kind == "question":
        return question_item(bp, ident)
    if kind == "comparison":
        return comparison_item(bp, ident)
    if kind == "finding":
        return finding_item(bp, ident)
    if kind == "golden":
        return golden_item(bp, ident)
    return file_item(bp, ident)
