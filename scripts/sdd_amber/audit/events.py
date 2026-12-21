"""Creating audit events (sections 3.14, 3.14.1, 8.4). :func:`create_event` is the only function that writes an
event file; ``audit new``, ``arch record`` (B07) and the rebuild (B08) all call it.

Events are immutable: this module never edits or deletes an existing event. The IDs are allocated here
(highest existing ID + 1).
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from sdd_amber import PLUGIN_ROOT
from sdd_amber.audit import index as audit_index, wording
from sdd_amber.blueprint import audit as audit_parse, mdtable
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.blueprint.spec import DASH, DECISION_RE
from sdd_amber.init.templating import render
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

DRAFT_SOURCE = ".amber/.state/audit-draft-source.md"
RECORDS = PLUGIN_ROOT / "templates" / "records"
BASIS = {"stated": "stated", "derived": "derived", "not-stated": "not stated", "not stated": "not stated"}
REQUIREMENT_TYPES = ("rule", "fixed", "out-of-scope")
_SOURCE_TOKEN = re.compile(r"^(prompt|extract|rebuild|comparison:A\d{5,}|inbox:\S+)$")
_BASIS_MARK = re.compile(r"\((?:stated|derived|not stated)(?:,[^)]*)?\)\s*$")


class AuditError(Exception):
    """A request the CLI refuses (exit code 1); nothing has been written."""

    def __init__(self, code: str, message: str, ref: Optional[str] = None) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.ref = ref


class EventResult:
    def __init__(self, event_id: str, path: Path, rel: str, requirement_ids: List[str], changed: List[str]) -> None:
        self.id = event_id
        self.path = path
        self.rel = rel
        self.requirement_ids = requirement_ids
        self.changed = changed


# --- numbering and names ----------------------------------------------------------------------------------

def next_event_id(bp: Blueprint) -> str:
    """``E<nnnnn>``: highest ID of any event file or heading + 1 (never reused)."""
    highest = 0
    if bp.audit_dir.is_dir():
        for path in bp.audit_dir.iterdir():
            found = re.match(r"^E(\d{5,})-", path.name)
            if found:
                highest = max(highest, int(found.group(1)))
    return "E%05d" % (highest + 1)


def slug(title: str, fallback: str) -> str:
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii").lower()
    plain = re.sub(r"[^a-z0-9]+", "-", plain).strip("-")
    if len(plain) > 40:
        cut = plain[:40]
        plain = cut[:cut.rfind("-")] if "-" in cut else cut
    return plain or fallback


# --- requirement input ----------------------------------------------------------------------------------

class RequirementInput:
    """One atomic requirement from the requirements JSON file."""

    def __init__(self, data: Any, position: int) -> None:
        where = "requirement %d" % position
        if not isinstance(data, dict):
            raise AuditError("audit-requirements", "%s must be a JSON object" % where)
        self.text = data.get("text")
        if not isinstance(self.text, str) or not self.text.strip() or "\n" in self.text.strip():
            raise AuditError("audit-requirements", "%s needs a one-line \"text\"" % where)
        self.text = " ".join(self.text.split())
        self.reason = data.get("reason")
        if self.reason is not None and (not isinstance(self.reason, str) or "\n" in self.reason.strip()):
            raise AuditError("audit-requirements", "%s: \"reason\" must be a one-line text or null" % where)
        self.reason = " ".join(self.reason.split()) if isinstance(self.reason, str) and self.reason.strip() else None
        self.origin = data.get("from")
        if self.origin is not None:
            lines = self.origin.get("lines") if isinstance(self.origin, dict) else None
            index = self.origin.get("source") if isinstance(self.origin, dict) else None
            if not isinstance(lines, list) or not lines or not all(isinstance(n, int) and not isinstance(n, bool)
                                                                    for n in lines) or not isinstance(index, int):
                raise AuditError("audit-requirements", "%s: \"from\" must be null or {\"source\": <index>, "
                                 "\"lines\": [<number>, ...]}" % where)
        self.type = data.get("type", "rule")
        kind = self.type.split(":", 1)[0] if isinstance(self.type, str) else None
        if kind not in ("rule", "fixed", "out-of-scope", "layer") or (kind == "layer" and ":" not in self.type):
            raise AuditError("audit-requirements", "%s: \"type\" must be rule, fixed, layer:<id> or out-of-scope" % where)
        self.rules = _string_list(data.get("rules"), where, "rules")
        self.covered = _string_list(data.get("covered"), where, "covered")
        self.note = data.get("note")
        if self.note is not None and not isinstance(self.note, str):
            raise AuditError("audit-requirements", "%s: \"note\" must be a text" % where)
        self.id = ""


def _string_list(value: Any, where: str, name: str) -> List[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise AuditError("audit-requirements", "%s: \"%s\" must be a list of rule IDs" % (where, name))
    return list(dict.fromkeys(value))


def parse_requirements(data: Any) -> List[RequirementInput]:
    if not isinstance(data, list):
        raise AuditError("audit-requirements", "the requirements file must contain a JSON list")
    return [RequirementInput(item, number) for number, item in enumerate(data, 1)]


# --- sources --------------------------------------------------------------------------------------------

def parse_source(text: str) -> List[str]:
    """Split a ``Source`` value into its tokens: prompt, extract, rebuild, comparison:<A-id>, inbox:<path>."""
    parts = [part.strip() for part in (text or "prompt").split(",") if part.strip()]
    if not parts:
        parts = ["prompt"]
    for part in parts:
        if not _SOURCE_TOKEN.match(part) or ".." in part.split(":", 1)[-1].split("/"):
            raise AuditError("audit-source", "invalid source %r: use prompt, extract, rebuild, comparison:<A-id> or "
                             "inbox:<path>, separated by commas" % part)
    return parts


def _line_label(numbers: Sequence[int]) -> str:
    runs = []  # type: List[str]
    ordered = sorted(set(numbers))
    start = previous = ordered[0]
    for number in ordered[1:] + [None]:  # type: ignore[list-item]
        if number is not None and number == previous + 1:
            previous = number
            continue
        runs.append(str(start) if start == previous else "%d\u2013%d" % (start, previous))
        if number is not None:
            start = previous = number
    return ("lines " if len(ordered) > 1 else "line ") + ", ".join(runs)


# --- text of one event ----------------------------------------------------------------------------------

def _cell(text: str) -> str:
    return mdtable.escape(" ".join(text.split()))


def _basis_text(reason: Optional[str], basis: str) -> str:
    if basis == "not stated" and not reason:
        return "Not stated."
    text = (reason or "").strip()
    return text if _BASIS_MARK.search(text) else "%s (%s)" % (text, basis)


def _requirement_rows(event_id: str, items: List[RequirementInput], sources: List[Any], tokens: List[str],
                      has_reason: bool) -> str:
    rows = ""
    several = len([t for t in tokens if t.startswith("inbox:")]) > 1
    for item in items:
        if item.reason:
            reason = _cell(item.reason)
        else:
            reason = "see business reason" if has_reason else "%s (not stated)" % DASH
        if item.origin is None or tokens[0] == "prompt" or not sources:
            origin = "prompt" if tokens[0] == "prompt" else DASH
        else:
            source = sources[item.origin["source"]]
            origin = _line_label(item.origin["lines"])
            if several:
                origin = "%s %s" % (source.label, origin)
        if item.note:
            origin += " (%s)" % _cell(item.note)
        names = []
        for rule_id in item.rules:
            names.append(rule_id + (" (already covered)" if rule_id in item.covered else ""))
        rules = ", ".join(names) if names else "%s (out of scope)" % DASH
        rows += "| %s | %s | %s | %s | %s |\n" % (item.id, _cell(item.text), reason, origin, rules)
    return rows


def _derived_rows(bp: Blueprint, rule_ids: Sequence[str]) -> str:
    entries = bp.entry_map()
    return "".join("| %s | %s |\n" % (rule_id, _cell(entries[rule_id].text)) for rule_id in rule_ids)


def _list(values: Sequence[str]) -> str:
    return ", ".join(values) if values else DASH


# --- the checks -----------------------------------------------------------------------------------------

def _check_references(bp: Blueprint, rules: Sequence[str], decisions: Sequence[str], relates: Sequence[str],
                      areas: Sequence[str], comparison: Optional[str]) -> None:
    entries = bp.entry_map()
    for rule_id in rules:
        if rule_id not in entries:
            raise AuditError("unknown-rule", "unknown rule %s" % rule_id, "rule:" + rule_id)
    decision_map = bp.decision_map()
    for decision_id in decisions:
        if not DECISION_RE.fullmatch(decision_id) or decision_id not in decision_map:
            raise AuditError("unknown-decision", "unknown decision %s" % decision_id, "decision:" + decision_id)
    known = {e.effective_id: e for e in bp.events}
    for event_id in relates:
        target = known.get(event_id)
        if target is None:
            raise AuditError("unknown-event", "unknown event %s in --relates" % event_id, "event:" + event_id)
        if target.kind not in ("feature", "feature-change"):
            raise AuditError("event-relates", "%s is a %s event; --relates names feature or feature-change events" % (
                event_id, target.kind), "event:" + event_id)
    for area in areas:
        if area not in bp.specs:
            raise AuditError("unknown-area", "unknown area or layer %s" % area, "area:" + area)
    if comparison and comparison not in {c.id for c in bp.comparisons}:
        raise AuditError("unknown-comparison", "unknown comparison %s" % comparison, "comparison:" + comparison)


def _check_requirements(bp: Blueprint, items: List[RequirementInput], rules: Sequence[str],
                        sources: List[Any]) -> None:
    entries = bp.entry_map()
    mapped = set()
    for number, item in enumerate(items, 1):
        label = "requirement %d" % number
        if item.origin is not None:
            if item.origin["source"] < 0 or item.origin["source"] >= len(sources):
                raise AuditError("audit-line", "%s: source index %d does not exist (%d source file(s))" % (
                    label, item.origin["source"], len(sources)))
            problem = wording.check_lines(sources[item.origin["source"]], item.origin["lines"])
            if problem:
                raise AuditError("audit-line", "%s: %s" % (label, problem))
        for rule_id in item.rules + item.covered:
            if rule_id not in entries:
                raise AuditError("unknown-rule", "%s names unknown rule %s" % (label, rule_id), "rule:" + rule_id)
        for rule_id in item.covered:
            if rule_id not in item.rules:
                raise AuditError("audit-covered", "%s: covered rule %s is not in its rules" % (label, rule_id))
            if rule_id in rules:
                raise AuditError("audit-covered", "%s: %s is a new rule and cannot be 'already covered'" % (
                    label, rule_id))
        if not item.rules and not item.type.startswith("out-of-scope"):
            raise AuditError("audit-requirement-no-rules",
                             "%s names no rule; map it to a rule or mark it out-of-scope" % label)
        if item.type == "fixed" and not any(entries[r].fixed for r in item.rules):
            raise AuditError("audit-requirement-type", "%s is of type fixed but names no fixed requirement" % label)
        if item.type.startswith("layer:"):
            layer = item.type.split(":", 1)[1]
            if layer not in bp.layer_ids and layer not in bp.layer_folders:
                raise AuditError("unknown-area", "%s: unknown layer %s" % (label, layer), "layer:" + layer)
            if not any(bp.owner_of_rule(r) == layer for r in item.rules):
                raise AuditError("audit-requirement-type", "%s is of type layer:%s but names no rule of that layer" % (
                    label, layer))
        for rule_id in item.rules:
            if rule_id not in item.covered:
                if rule_id not in rules:
                    raise AuditError("audit-rule-not-listed", "%s maps to %s, which is not in --rules; add it there or "
                                     "mark it covered" % (label, rule_id), "rule:" + rule_id)
                mapped.add(rule_id)
    for rule_id in rules:
        if rule_id not in mapped:
            raise AuditError("audit-rule-unmapped", "new rule %s is implied by no requirement" % rule_id,
                             "rule:" + rule_id)


def _check_wording(texts: Dict[str, Optional[str]], sources: List[Any]) -> None:
    if not sources:
        return
    for where, text in texts.items():
        if not text:
            continue
        found = wording.reuse(text, sources)
        if found:
            raise AuditError("audit-user-wording", "%s repeats the user's wording (%s); rewrite it in new words" % (
                where, found))


# --- the one entry point --------------------------------------------------------------------------------

def create_event(bp: Blueprint, kind: str, title: str, *, source: str = "prompt",
                 areas: Optional[Sequence[str]] = None, rules: Sequence[str] = (), decisions: Sequence[str] = (),
                 relates: Sequence[str] = (), comparison: Optional[str] = None, summary: str = "",
                 reason: Optional[str] = None, reason_basis: str = "not-stated",
                 requirements: Optional[List[RequirementInput]] = None, readiness: Optional[str] = None,
                 assumptions: Optional[str] = None, sources: Optional[List[wording.Source]] = None,
                 sections: Optional[Dict[str, str]] = None, today: Optional[str] = None) -> EventResult:
    """Check the input, allocate the next ID, write ``E<id>-<kind>-<title>.md`` atomically and regenerate the
    audit index. Raises :class:`AuditError` (nothing written) for anything the checks of section 8.4 refuse.

    * ``kind``: ``feature``, ``feature-change``, ``baseline``, ``architecture`` or ``rebuild``.
    * ``rules``: the rules the event adds or changes (for a baseline all confirmed rules); ``requirements`` are
      mapped to them (feature kinds only).
    * ``sources``: the source notes used only for checks and line numbers (never copied into the event).
    * ``sections``: extra text blocks of the kinds ``architecture`` (``question``, ``result_rows``, ``why``,
      ``comparison_link``, ``decision_link``) and ``rebuild`` (``layer_lines``, ``model_lines``,
      ``verification_result``, ``report_path``).
    """
    if kind not in audit_parse.KINDS:
        raise AuditError("usage", "kind must be one of %s" % ", ".join(audit_parse.KINDS))
    title = " ".join((title or "").split())
    if not title:
        raise AuditError("usage", "an event needs a title")
    tokens = parse_source(source)
    rules = list(dict.fromkeys(rules))
    decisions = list(dict.fromkeys(decisions))
    relates = list(dict.fromkeys(relates))
    sources = list(sources or [])
    sections = sections or {}
    feature_kind = kind in ("feature", "feature-change")
    if kind == "feature-change" and not relates:
        raise AuditError("event-relates", "a feature-change event needs --relates naming the earlier event")
    if kind == "baseline" and not rules:
        raise AuditError("usage", "a baseline event needs --rules")
    _check_references(bp, rules, decisions, relates, list(areas or []), comparison)
    owners = []  # type: List[str]
    for rule_id in rules:
        owner = bp.owner_of_rule(rule_id)
        if owner and owner not in owners:
            owners.append(owner)
    area_list = list(areas) if areas else owners
    business = None  # type: Optional[str]
    items = []  # type: List[RequirementInput]
    if feature_kind:
        if not summary.strip() or "\n" in summary.strip():
            raise AuditError("usage", "a feature event needs a one- or two-sentence --summary on one line")
        items = list(requirements or [])
        if not items:
            raise AuditError("audit-requirements", "a feature event needs at least one atomic requirement "
                             "(--requirements-file)")
        needs_source = any(not token.startswith(("extract", "rebuild", "comparison")) for token in tokens)
        if needs_source and not sources:
            raise AuditError("audit-source-missing", "no source text to check against: write the request to %s "
                             "(source prompt) or give --source-file" % DRAFT_SOURCE)
        basis = BASIS.get(reason_basis)
        if basis is None:
            raise AuditError("usage", "--reason-basis must be stated, derived or not-stated")
        if reason and reason.strip():
            business = _basis_text(" ".join(reason.split()), basis)
        elif basis != "not stated":
            raise AuditError("usage", "--reason-basis %s needs --reason" % reason_basis)
        _check_requirements(bp, items, rules, sources)
        _check_wording(dict([("the summary", summary), ("the business reason", reason)] + [
            ("requirement %d" % n, item.text) for n, item in enumerate(items, 1)] + [
            ("the reason of requirement %d" % n, item.reason) for n, item in enumerate(items, 1)] + [
            ("the readiness text", readiness), ("the assumptions", assumptions)]), sources)
    event_id = next_event_id(bp)
    for number, item in enumerate(items, 1):
        item.id = "%s.R%d" % (event_id, number)
    day = today or date.today().isoformat()
    name = "%s-%s-%s.md" % (event_id, kind, slug(title, kind))
    values = {"id": event_id, "title": title, "kind": kind, "date": day, "source": ", ".join(tokens),
              "areas": _list(area_list), "rules": _list(rules), "decisions": _list(decisions),
              "relates": _list(relates), "comparison": comparison or DASH, "summary": summary.strip()}
    template = {"feature": "event-feature.md", "feature-change": "event-feature.md", "baseline": "event-baseline.md",
                "architecture": "event-architecture.md", "rebuild": "event-rebuild.md"}[kind]
    if feature_kind:
        values.update({
            "business_reason": business or "Not stated.",
            "requirement_rows": _requirement_rows(event_id, items, sources, tokens, bool(business)),
            "readiness": (readiness or ("Path A, checked by Claude." if tokens == ["prompt"] else "Not recorded.")).strip(),
            "derived_rule_rows": _derived_rows(bp, rules),
            "assumptions": (assumptions or "None.").strip()})
    elif kind == "baseline":
        values["derived_rule_rows"] = _derived_rows(bp, rules)
    else:
        if kind == "architecture":
            values.update({"question": summary.strip() or title,
                           "result_rows": "| %s | prescribed by the user | %s | no |\n" % (DASH, DASH),
                           "why": "No comparison was run: the technology was prescribed by the user.",
                           "comparison_link": DASH, "decision_link": decisions[0] if decisions else DASH})
        values.update({key: (value or "").rstrip("\n") for key, value in sections.items()})
    text = render(read_text_lf(RECORDS / template), values)
    if not text.endswith("\n"):
        text += "\n"
    path = bp.audit_dir / name
    atomic_write_text(path, text)
    draft = bp.root / DRAFT_SOURCE
    if kind in ("feature", "feature-change") and draft.is_file() and tokens == ["prompt"]:
        draft.unlink()
    changed = [bp.rel(path)] + audit_index.write_index(bp)
    return EventResult(event_id, path, bp.rel(path), [item.id for item in items], changed)
