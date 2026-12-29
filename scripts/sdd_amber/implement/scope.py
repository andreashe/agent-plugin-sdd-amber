"""Preconditions and scope of ``implement start`` (section 5.12; implement-1 .. implement-6).

All failed preconditions are collected and reported together; nothing is written before every check passed.

Definitions (D-record of B09):

* A feature event is *ready* when its ``Source`` is ``prompt`` (path A: Claude checked it in that conversation), or its
  ``Readiness`` section is present, is not ``Not recorded.`` and shows no failed point (a line saying ``not ready``,
  ``not passed``, ``failed`` or an unticked ``[ ]`` point).
* A rule *belongs to* the events that list it in the ``Rules`` header or in a requirement row; the latest of the
  ``feature`` and ``feature-change`` events decides whether it is ready.
* A question *concerns* a rule in scope when it is unanswered (or answered invalidly) and its title, context,
  evidence, options or suggestion name a rule ID in scope, or name the ID of an event of the scope and the question's
  area is an area of the scope.
* Without an explicit selection (no rule IDs, no ``--feature``) rules that are not ready are left out and reported;
  an explicit selection that contains a rule that is not ready fails the start. The same holds for rules that an
  unanswered question concerns (implement-40).
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from sdd_amber.audit import status as audit_status
from sdd_amber.blueprint import inbox as inbox_parse, spec as spec_mod, validate as validate_mod
from sdd_amber.blueprint.audit import Event
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.rebuild_config import preconditions

FEATURE_KINDS = ("feature", "feature-change")
# A point fails only when a line (or the value after its "Label:") STARTS with the marker. A word inside a sentence
# ("a failed write ends with a non-zero status") describes behavior and is not a failed check.
_NOT_READY = re.compile(
    r"^\s*(?:[-*]\s*)?(?:[^:\n]{0,60}:\s*)?(?:not ready|not passed|failed)\b|^\s*(?:[-*]\s*)?\[ \]",
    re.I | re.M)


class PreconditionError(Exception):
    """One or more preconditions failed; ``problems`` is ``[(code, text)]``."""

    def __init__(self, problems: List[Tuple[str, str]]) -> None:
        Exception.__init__(self, "; ".join(text for _, text in problems))
        self.problems = problems


class Scope:
    def __init__(self) -> None:
        self.areas = []       # type: List[str]                      in dependency order
        self.rules = {}       # type: Dict[str, List[spec_mod.Entry]] area -> testable planned rules in scope
        self.events = []      # type: List[str]
        self.refs = []        # type: List[Dict[str, str]]
        self.skipped = []     # type: List[Dict[str, str]]           rules left out: {"rule", "reason"}
        self.review_rules = []  # type: List[str]                    planned `Verify: review` rules the review checks

    @property
    def rule_ids(self) -> List[str]:
        return [e.id for area in self.areas for e in self.rules[area]]


def readiness(event: Event) -> Tuple[bool, str]:
    """``(ready, why)`` for a feature event (see the module docstring)."""
    if "prompt" in [part.strip() for part in event.source.split(",")]:
        return True, "path A, checked by Claude"
    body = (event.bodies.get("Readiness") or "").strip()
    if not body or body.lower().rstrip(".") == "not recorded":
        return False, "the Readiness section of %s is empty or not recorded" % event.effective_id
    if _NOT_READY.search(body):
        return False, "the readiness check of %s shows a point that did not pass" % event.effective_id
    return True, "readiness check passed"


def _events_of_rules(bp: Blueprint) -> Dict[str, List[Event]]:
    found = {}  # type: Dict[str, List[Event]]
    for event in sorted(bp.events, key=lambda e: e.effective_id):
        if event.kind not in FEATURE_KINDS:
            continue
        ids = list(event.rules)
        for requirement in event.reqs:
            ids += requirement.rules
        for rule_id in dict.fromkeys(ids):
            found.setdefault(rule_id, []).append(event)
    return found


def _feature_rules(bp: Blueprint, event_id: str) -> Optional[List[str]]:
    """Rules of a feature (with its change events) or of a single ``feature-change`` event; ``None`` if unknown."""
    events = {e.effective_id: e for e in bp.events}
    event = events.get(event_id)
    if event is None or event.kind not in FEATURE_KINDS:
        return None
    if event.kind == "feature":
        for view in audit_status.feature_views(bp):
            if view.event.effective_id == event_id:
                return list(view.rule_ids)
    ids = list(event.rules)
    for requirement in event.reqs:
        ids += requirement.rules
    return list(dict.fromkeys(ids))


def _open_questions(bp: Blueprint) -> List[inbox_parse.Question]:
    found = []
    for question in bp.questions():
        state, _ = inbox_parse.answer_state(question)
        if state in ("unanswered", "invalid"):
            found.append(question)
    return found


def _mentions(question: inbox_parse.Question, token: str) -> bool:
    text = " ".join([question.title, question.context, question.evidence, question.suggested] +
                    [value for _, value in question.options])
    return re.search(r"(?<![A-Za-z0-9-])%s(?![A-Za-z0-9-])" % re.escape(token), text) is not None


def _leave_out_questioned(bp: Blueprint, kept: List[str], owners: Dict[str, List[Event]]) -> Dict[str, str]:
    """``rule -> question ID`` for the rules an unanswered question concerns."""
    areas = {bp.owner_of_rule(r) for r in kept}
    found = {}  # type: Dict[str, str]
    for question in _open_questions(bp):
        for rule_id in kept:
            event = owners[rule_id][-1].effective_id
            if _mentions(question, rule_id) or (question.area in areas and _mentions(question, event)):
                found.setdefault(rule_id, question.id)
    return found


def concerning_questions(bp: Blueprint, scope: Scope) -> List[str]:
    """IDs of unanswered questions that concern a rule in scope (see the module docstring)."""
    rule_ids = scope.rule_ids
    found = []
    for question in _open_questions(bp):
        by_rule = [r for r in rule_ids if _mentions(question, r)]
        by_event = [e for e in scope.events if _mentions(question, e)] if question.area in scope.areas else []
        if by_rule or by_event:
            found.append("%s (%s)" % (question.id, ", ".join(by_rule + by_event)))
    return found


def _select(bp: Blueprint, area: Optional[str], feature: Optional[str], rules: List[str],
            problems: List[Tuple[str, str]], with_review: bool = False) -> Scope:
    scope = Scope()
    entries = bp.entry_map()
    named = bool(rules or feature)
    candidates = []  # type: List[str]
    if area is not None and area not in bp.area_folders:
        problems.append(("unknown-area", "no area named %s" % area))
    for rule_id in rules:
        if rule_id not in entries:
            problems.append(("unknown-rule", "no rule or fixed requirement %s" % rule_id))
        elif entries[rule_id].status != "planned":
            problems.append(("rule-not-planned", "%s is %s, not planned" % (rule_id, entries[rule_id].status)))
        else:
            candidates.append(rule_id)
    feature_ids = None  # type: Optional[List[str]]
    if feature:
        feature_ids = _feature_rules(bp, feature)
        if feature_ids is None:
            problems.append(("unknown-feature", "no feature event %s" % feature))
    if rules:
        pool = candidates if feature_ids is None else [r for r in candidates if r in feature_ids]
    elif feature_ids is not None:
        pool = [r for r in feature_ids if r in entries and entries[r].status == "planned"]
    else:
        pool = [e.id for e in bp.all_entries() if e.status == "planned" and not e.struck]
    if area is not None:
        pool = [r for r in pool if bp.owner_of_rule(r) == area]
    owners = _events_of_rules(bp)
    kept = []  # type: List[str]
    for rule_id in dict.fromkeys(pool):
        entry = entries[rule_id]
        owner = bp.owner_of_rule(rule_id)
        why = None  # type: Optional[str]
        hard = False
        if with_review and entry.verify == "review":
            # checked by the review loop and promoted when no finding about it stays open (implement-26)
            if owner in bp.area_folders and owners.get(rule_id):
                ready, reason = readiness(owners[rule_id][-1])
                if not ready:
                    scope.skipped.append({"rule": rule_id, "reason": "%s (%s)" % (reason, owners[rule_id][-1].effective_id)})
                    continue
            scope.review_rules.append(rule_id)
            continue
        if owner not in bp.area_folders:
            why = "rule of layer %s: implement builds rules of areas only" % owner
            hard = named and rule_id in rules
        elif entry.verify != "test":
            why = "verified by review: nothing to build or test"
        elif not owners.get(rule_id):
            why = "belongs to no feature event (planned outside resolve)"
            hard = named
        else:
            ready, reason = readiness(owners[rule_id][-1])
            if not ready:
                why = "%s (%s)" % (reason, owners[rule_id][-1].effective_id)
                hard = named
        if why is None:
            kept.append(rule_id)
        elif hard:
            problems.append(("feature-not-ready", "%s: %s" % (rule_id, why)))
        else:
            scope.skipped.append({"rule": rule_id, "reason": why})
    if not named:
        questioned = _leave_out_questioned(bp, kept, owners)
        if len(questioned) < len(kept):     # nothing left: keep them, so that the start names the questions
            scope.skipped += [{"rule": r, "reason": "%s in inbox/questions.md is not answered" % q}
                              for r, q in questioned.items()]
            kept = [r for r in kept if r not in questioned]
    if not kept and not scope.review_rules and not problems:
        extra = (" (left out: %s)" % "; ".join("%s: %s" % (s["rule"], s["reason"]) for s in scope.skipped[:5])
                 if scope.skipped else "")
        problems.append(("empty-scope", "no planned rule of a ready feature is in scope" + extra))
    order = [a for a in preconditions.proposed_build_order(bp) if a in {bp.owner_of_rule(r) for r in kept}]
    for name in order:
        scope.areas.append(name)
        scope.rules[name] = [entries[r] for r in kept if bp.owner_of_rule(r) == name]
    events = []  # type: List[str]
    for rule_id in kept:
        for event in owners.get(rule_id, [])[-1:]:
            if event.effective_id not in events:
                events.append(event.effective_id)
    scope.events = events
    if rules:
        scope.refs = [{"ref": "rule:" + r} for r in rules]
    elif feature:
        scope.refs = [{"ref": "event:" + feature}]
    elif area:
        scope.refs = [{"ref": "area:" + area}]
    else:
        scope.refs = [{"ref": "event:" + e} for e in events]
    return scope


def check(bp: Blueprint, area: Optional[str] = None, feature: Optional[str] = None,
          rules: Optional[List[str]] = None, rebuild_state: Optional[str] = None, with_review: bool = False) -> Scope:
    """Run every precondition. Returns the scope or raises :class:`PreconditionError` with all problems."""
    problems = []  # type: List[Tuple[str, str]]
    errors = validate_mod.errors_of(validate_mod.validate(bp))
    if errors:
        problems.append(("validation", "validate reports %d error(s), e.g. %s" % (
            len(errors), "; ".join(i.message for i in errors[:3]))))
    config = bp.config
    if not config.get("testCommand"):
        problems.append(("no-test-command", "amber.json has no testCommand; implement needs the tests to run"))
    if rebuild_state:
        problems.append(("rebuild-running", "a rebuild is in progress (%s); finish or abort it first" %
                         rebuild_state))
    scope = _select(bp, area, feature, list(rules or []), problems, with_review)
    if scope.areas:
        open_questions = concerning_questions(bp, scope)
        if open_questions:
            problems.append(("open-questions", "unanswered question(s) in inbox/questions.md concern rules in "
                             "scope: %s; run /sdd-amber:resolve and answer them first" % ", ".join(open_questions)))
    if problems:
        raise PreconditionError(problems)
    return scope
