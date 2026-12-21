"""The steps of a comparison as library functions (the CLI in :mod:`.commands` and the rebuild's phase 1 call them).

Every function loads the state, checks the step, does its work, writes the state last and returns a plain dict
(``exitCode``, ``changed`` and the step-specific fields). Refusals raise :class:`~.state.ArchError`.
"""
from __future__ import annotations

import os
import re
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from sdd_amber import PLUGIN_ROOT
from sdd_amber.arch import brief as brief_mod, metrics as metrics_mod, record as record_mod, scoring
from sdd_amber.arch import state as st, variants as variants_mod
from sdd_amber.arch.state import ArchError
from sdd_amber.blueprint import decision_ops, index as index_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.blueprint.spec import DASH, RULE_ID_RE
from sdd_amber.init.templating import render
from sdd_amber.machine import jsonio
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

TRIGGERS = ("T1", "T2", "T3", "T4", "T5")
TRIGGER_TEXT = {"T1": "supersedes or contradicts a technology decision",
                "T2": "new external dependency of architectural weight",
                "T3": "touches the code of several areas at once",
                "T4": "persisted data or a contract changes incompatibly",
                "T5": "new top-level module or layer, or changed communication between modules"}
RECENT_DAYS = 30


def _split(values: Optional[str]) -> List[str]:
    return [v.strip() for v in re.split(r"[,\s]+", values or "") if v.strip()]


def _require_tech(bp: Blueprint) -> None:
    if not (bp.layers_dir / "tech").is_dir():
        raise ArchError("no-tech-layer", "the blueprint has no layers/tech folder (add it with "
                        "`sdd-amber layer add tech`)", "layer:tech", 2)


def _open_with_topic(bp: Blueprint, topic: str) -> Optional[Dict[str, Any]]:
    for cid in st.list_ids(bp):
        try:
            state = st.load_state(bp, cid)
        except ArchError:
            continue
        if state.get("topic", "").strip().lower() == topic.lower() and state["step"] not in ("done", "blocked"):
            return state
    return None


def _recent_with_topic(bp: Blueprint, topic: str, today: str) -> Optional[Dict[str, Any]]:
    """A finished comparison of the same topic younger than 30 days whose decision is not superseded."""
    limit = (date.fromisoformat(today) - timedelta(days=RECENT_DAYS)).isoformat()
    decisions = bp.decision_map()
    for cid in reversed(st.list_ids(bp)):
        try:
            state = st.load_state(bp, cid)
        except ArchError:
            continue
        record = state.get("record") or {}
        if state.get("topic", "").strip().lower() != topic.lower() or state["step"] != "done":
            continue
        found = decisions.get(record.get("decision") or "")
        if state.get("created", "") > limit and found is not None and not found.superseded_by:
            return state
    return None


# --- arch new -------------------------------------------------------------------------------------------------

def new_comparison(bp: Blueprint, topic: str, areas: List[str], rules: List[str], trigger: Optional[str] = None,
                   started_by: str = "ai", preference: Optional[str] = None, supersedes: Optional[List[str]] = None,
                   force: bool = False, today: Optional[str] = None) -> Dict[str, Any]:
    _require_tech(bp)
    topic = " ".join((topic or "").split())
    if not topic:
        raise ArchError("usage", "--topic must not be empty", exit_code=2)
    if not areas:
        raise ArchError("usage", "--areas needs at least one area", exit_code=2)
    for area in areas:
        if area not in bp.specs:
            raise ArchError("unknown-area", "unknown area or layer %s" % area, "area:" + area)
    entries = bp.entry_map()
    for rule_id in rules:
        if not RULE_ID_RE.fullmatch(rule_id) or rule_id not in entries:
            raise ArchError("unknown-rule", "unknown rule %s" % rule_id, "rule:" + rule_id)
        if entries[rule_id].status == "removed":
            raise ArchError("removed-rule", "%s is removed and cannot be in scope" % rule_id, "rule:" + rule_id)
    if trigger is not None and trigger not in TRIGGERS:
        raise ArchError("usage", "--trigger must be one of %s" % ", ".join(TRIGGERS), exit_code=2)
    if started_by not in ("ai", "user"):
        raise ArchError("usage", "--started-by must be ai or user", exit_code=2)
    supersedes = list(dict.fromkeys(supersedes or []))
    lookup = bp.decision_map()
    for decision_id in supersedes:
        found = lookup.get(decision_id)
        if found is None or found.owner != "tech":
            raise ArchError("unknown-decision", "%s is not a decision of layers/tech" % decision_id,
                            "decision:" + decision_id)
        if found.superseded_by:
            raise ArchError("already-superseded", "%s is already %s" % (decision_id, found.status),
                            "decision:" + decision_id)
    day = today or date.today().isoformat()
    model_info = st.models(bp)
    existing = _open_with_topic(bp, topic)
    if existing is not None:
        return {"exitCode": 0, "resumed": True, "comparison": existing["id"], "state": existing,
                "models": existing["models"], "changed": [], "next": st.next_action(bp, existing)}
    recent = None if force else _recent_with_topic(bp, topic, day)
    if recent is not None:
        raise ArchError("recent-comparison", "comparison %s on the same topic is less than %d days old and its "
                        "decision %s still applies; follow it (or pass --force)" % (
                            recent["id"], RECENT_DAYS, recent["record"]["decision"]), "comparison:" + recent["id"])
    st.settings(bp)  # refuse a broken architecture configuration early
    cid = st.next_id(bp)
    folder = st.comparison_dir(bp, cid)
    folder.mkdir(parents=True, exist_ok=False)
    brief_path = folder / "brief.md"
    atomic_write_text(brief_path, brief_mod.initial_text(bp, cid, topic, areas, rules, trigger, supersedes, day))
    state = st.new_state(cid, topic, areas, rules, trigger, started_by, preference, supersedes, model_info, day)
    changed = [bp.rel(brief_path), st.save_state(bp, state)]
    return {"exitCode": 0, "resumed": False, "comparison": cid, "state": state, "models": state["models"],
            "changed": changed, "next": st.next_action(bp, state)}


# --- arch metrics ---------------------------------------------------------------------------------------------

def _block(bp: Blueprint, state: Dict[str, Any], reason: str) -> List[str]:
    """Set ``blocked`` and write an inbox item. Returns the changed paths (state last)."""
    from sdd_amber.inbox import ops as inbox_ops
    text = ("Architecture comparison %s (%s) is blocked.\n\nReason:\n%s\n\nFolder: %s\n\nDecide how to continue: "
            "narrow the rules in scope, add constraints, or prescribe a solution (recorded as a decision with "
            "Origin: user)." % (state["id"], state["topic"], reason,
                                bp.rel(st.comparison_dir(bp, state["id"]))))
    known = [a for a in state.get("areas") or [] if a in bp.specs]
    path = inbox_ops.add_note(bp, text, kind="note", areas=known, source="architect")
    state["step"] = "blocked"
    state["reason"] = reason
    state["inbox"] = bp.rel(path)
    return [bp.rel(path), st.save_state(bp, state)]


def _score_files_present(folder) -> List[str]:
    return sorted(p.name for p in folder.glob("scores-*.json"))


def run_metrics(bp: Blueprint, cid: str) -> Dict[str, Any]:
    state = st.load_state(bp, cid)
    folder = st.comparison_dir(bp, cid)
    if state["step"] == "judge" and not _score_files_present(folder):
        pass  # the designer changed the variants before judging: measure again
    elif state["step"] not in ("design", "repair"):
        raise ArchError("wrong-step", "comparison %s is at step %s; arch metrics runs at design or repair" % (
            cid, state["step"]), "comparison:" + cid)
    conf = st.settings(bp)
    brief_path = folder / "brief.md"
    brief = brief_mod.parse(bp, read_text_lf(brief_path) if brief_path.is_file() else "", state.get("rules") or [])
    if not brief_path.is_file():
        brief.problems.insert(0, "brief.md is missing")
    found = variants_mod.load(bp, folder, brief, conf["maxVariants"])
    entries = {}  # type: Dict[str, Any]
    viable, excluded = [], {}  # type: ignore[var-annotated]
    problems = ["brief: " + p for p in brief.problems]
    warnings = list(brief.warnings)
    if not found:
        problems.append("no variant files (variant-a.json, ...)")
    for variant in found:
        warnings.extend(variant.warnings)
        if not variant.valid:
            entry = metrics_mod.empty_entry(variant)
            entry.update({"excluded": True, "excludedReason": "invalid", "uncoveredRules": [],
                          "problems": variant.problems})
            excluded[variant.id] = "invalid"
            problems.extend("variant %s: %s" % (variant.id, p) for p in variant.problems)
        else:
            entry = metrics_mod.measure(variant, brief.rules)
            missing = metrics_mod.uncovered(variant, brief.rules)
            entry.update({"excluded": bool(missing), "excludedReason": "knock-out" if missing else None,
                          "uncoveredRules": missing, "problems": []})
            if missing:
                excluded[variant.id] = "knock-out"
                problems.append("variant %s: uncovered rules %s" % (variant.id, ", ".join(missing)))
            else:
                viable.append(variant.id)
        entries[variant.id] = jsonio.order_keys(entry, ["title", "excluded", "excludedReason", "uncoveredRules",
                                                        "problems"])
    if brief.problems:
        viable = []
    document = jsonio.document("metrics", {
        "comparison": cid, "rulesInScope": brief.rules, "scenarios": brief.scenarios, "viable": viable,
        "briefProblems": brief.problems, "warnings": warnings, "variants": entries})
    metrics_path = folder / "metrics.json"
    atomic_write_text(metrics_path, jsonio.dumps(document))
    changed = [bp.rel(metrics_path)]
    state.update({"viable": viable, "excluded": excluded, "rejections": {}, "passes": [1, 2], "thirdPass": False,
                  "scoring": None, "reason": None})
    if viable:
        if len(viable) == 1:
            state["step"] = "record"
            state["scoring"] = {"noAlternative": True, "winner": viable[0], "final": {}, "passes": {},
                                "ranking": viable, "agreed": None, "tieBreak": {"rule": "none", "candidates": []},
                                "constraintViolations": {}}
        else:
            state["step"] = "judge"
        changed.append(st.save_state(bp, state))
        code = 0
    elif not state.get("repairUsed"):
        state["step"] = "repair"
        state["repairUsed"] = True
        state["reason"] = "\n".join(problems)
        changed.append(st.save_state(bp, state))
        code = 1
    else:
        changed += _block(bp, state, "\n".join(problems))
        code = 1
    return {"exitCode": code, "comparison": cid, "step": state["step"], "viable": viable, "excluded": excluded,
            "problems": problems, "warnings": warnings, "metrics": document, "changed": changed,
            "next": st.next_action(bp, state)}


# --- arch score -----------------------------------------------------------------------------------------------

def _load_metrics(bp: Blueprint, cid: str) -> Dict[str, Any]:
    data, error = st.read_json(st.comparison_dir(bp, cid) / "metrics.json")
    if error or not isinstance(data, dict):
        raise ArchError("arch-metrics", "metrics.json of %s is missing or broken; run arch metrics" % cid,
                        "comparison:" + cid, 2)
    return data


def _viable_variants(bp: Blueprint, state: Dict[str, Any]) -> Dict[str, variants_mod.Variant]:
    folder = st.comparison_dir(bp, state["id"])
    result = {}
    for letter in state["viable"]:
        variant = variants_mod.Variant(letter, folder / ("variant-%s.json" % letter))
        data, error = st.read_json(variant.path)
        if error or not isinstance(data, dict):
            raise ArchError("arch-variant", "variant-%s.json of %s is missing or broken" % (letter, state["id"]),
                            "comparison:" + state["id"], 2)
        variant.data = data
        result[letter] = variant
    return result


def load_score_files(bp: Blueprint, state: Dict[str, Any]) -> Dict[int, Dict[str, Any]]:
    folder = st.comparison_dir(bp, state["id"])
    found = {}
    for number in state.get("passes") or []:
        data, error = st.read_json(folder / st.score_file(number))
        if not error and isinstance(data, dict):
            found[number] = data
    return found


def run_score(bp: Blueprint, cid: str) -> Dict[str, Any]:
    state = st.load_state(bp, cid)
    if state["step"] == "record" and (state.get("scoring") or {}).get("noAlternative"):
        return {"exitCode": 0, "comparison": cid, "step": "record", "noAlternative": True, "changed": [],
                "scoring": state["scoring"], "rejected": {}, "missing": [], "next": st.next_action(bp, state)}
    if state["step"] not in ("judge", "record"):
        raise ArchError("wrong-step", "comparison %s is at step %s; arch score runs after judging" % (
            cid, state["step"]), "comparison:" + cid)
    conf = st.settings(bp)
    metrics = _load_metrics(bp, cid)
    variants = _viable_variants(bp, state)
    folder = st.comparison_dir(bp, cid)
    accepted, rejected, missing, changed = {}, {}, [], []  # type: ignore[var-annotated]
    blocked_reason = None
    for number in state["passes"]:
        path = folder / st.score_file(number)
        if not path.is_file():
            missing.append(number)
            continue
        data, error = st.read_json(path)
        problems = [error] if error else scoring.validate_file(data, number, st.pass_order(state["viable"], number),
                                                               variants, metrics.get("variants", {}))
        if not problems:
            accepted[number] = data
            continue
        rejected[number] = problems
        count = int(state["rejections"].get(str(number), 0)) + 1
        state["rejections"][str(number)] = count
        target = folder / ("scores-%d.rejected-%d.json" % (number, count))
        os.replace(str(path), str(target))
        changed += [bp.rel(path), bp.rel(target)]
        if count >= 2:
            blocked_reason = "scores-%d.json was rejected twice: %s" % (number, "; ".join(problems[:5]))
    result = {"comparison": cid, "rejected": {str(k): v for k, v in rejected.items()}, "missing": missing,
              "thirdPassNeeded": False}  # type: Dict[str, Any]
    if blocked_reason:
        changed += _block(bp, state, blocked_reason)
        result.update({"exitCode": 1, "step": "blocked", "changed": changed, "next": st.next_action(bp, state)})
        return result
    if rejected or missing:
        state["step"] = "judge"
        changed.append(st.save_state(bp, state))
        result.update({"exitCode": 1, "step": "judge", "changed": changed, "next": st.next_action(bp, state)})
        return result
    violations = {}  # type: Dict[str, str]
    for number in sorted(accepted):
        for letter, text in sorted((accepted[number].get("constraintViolations") or {}).items()):
            violations.setdefault(letter, "pass %d: %s" % (number, " ".join(str(text).split())))
    decided = scoring.decide({n: accepted[n]["variants"] for n in accepted}, conf["weights"],
                             metrics.get("variants", {}), conf["tieMargin"], violations)
    for number in accepted:
        decided["passes"][str(number)]["order"] = list(accepted[number]["order"])
    state["scoring"] = decided
    if decided["thirdPassNeeded"]:
        state["passes"] = [1, 2, 3]
        state["thirdPass"] = True
        state["step"] = "judge"
        result["thirdPassNeeded"] = True
        code = 0
    elif decided["winner"] is None:
        changed += _block(bp, state, "every judged variant contradicts a constraint: %s" % "; ".join(
            "%s: %s" % item for item in sorted(violations.items())))
        result.update({"exitCode": 1, "step": "blocked", "scoring": decided, "changed": changed,
                       "next": st.next_action(bp, state)})
        return result
    else:
        state["step"] = "record"
        code = 0
    changed.append(st.save_state(bp, state))
    result.update({"exitCode": code, "step": state["step"], "scoring": decided, "changed": changed,
                   "next": st.next_action(bp, state)})
    return result


# --- arch record ----------------------------------------------------------------------------------------------

def _preference_matches(  # D00073
        state: Dict[str, Any], winner: Dict[str, Any]) -> bool:
    preference = " ".join((state.get("preference") or "").split()).lower()
    if state.get("startedBy") != "user" or not preference:
        return False
    texts = [winner.get("title", ""), winner.get("summary", "")]
    texts += [e.get("name", "") for e in winner.get("externalDependencies") or [] if isinstance(e, dict)]
    return any(preference in " ".join(str(t).split()).lower() for t in texts)


def run_record(bp: Blueprint, cid: str, today: Optional[str] = None) -> Dict[str, Any]:
    from sdd_amber.audit import events as audit_events
    state = st.load_state(bp, cid)
    if state["step"] == "done":
        return {"exitCode": 0, "comparison": cid, "step": "done", "record": state["record"], "changed": [],
                "next": st.next_action(bp, state)}
    if state["step"] != "record":
        raise ArchError("wrong-step", "comparison %s is at step %s; arch record runs after arch score" % (
            cid, state["step"]), "comparison:" + cid)
    _require_tech(bp)
    day = today or date.today().isoformat()
    folder = st.comparison_dir(bp, cid)
    folder_rel = bp.rel(folder)
    metrics = _load_metrics(bp, cid)
    scoring_data = state["scoring"] or {}
    winner = scoring_data.get("winner")
    winner_data = _viable_variants(bp, state)[winner].data
    score_files = {} if scoring_data.get("noAlternative") else load_score_files(bp, state)
    record = dict(state.get("record") or {})
    record["winner"] = winner
    record["supersedes"] = [d for d in winner_data.get("supersedes") or []]
    record["origin"] = "user" if _preference_matches(state, winner_data) else "ai"
    changed = []  # type: List[str]
    if not record.get("decision"):
        title = "%s: %s" % (state["topic"], winner_data.get("title", "variant " + winner))
        try:
            path, files = decision_ops.new_decision(bp, "tech", title, origin=record["origin"],
                                                    supersedes=record["supersedes"], today=day)
        except decision_ops.DecisionError as exc:
            raise ArchError(exc.code, exc.message, exc.ref)
        decision_id = path.name.split("-", 1)[0]
        sections = record_mod.decision_sections(state, metrics, winner_data, folder_rel)
        template = read_text_lf(PLUGIN_ROOT / "templates" / "records" / "decision.md")
        rules = metrics.get("rulesInScope") or []
        atomic_write_text(path, render(template, dict(sections, **{
            "id": decision_id, "title": " ".join(title.split()), "status": "accepted", "date": day,
            "origin": record["origin"], "supersedes": ", ".join(record["supersedes"]) or DASH,
            "rules": ", ".join(rules) or DASH})))
        record["decision"] = decision_id
        record["decisionPath"] = bp.rel(path)
        changed += files
        state["record"] = record
        changed.append(st.save_state(bp, state))  # a crash after this point never creates a second decision
        bp = Blueprint(bp.root)
    result_path = folder / "result.md"
    atomic_write_text(result_path, record_mod.result_markdown(state, metrics, score_files, record["decision"],
                                                              folder_rel))
    changed.append(bp.rel(result_path))
    if not record.get("event"):
        bp = Blueprint(bp.root)
        if state.get("trigger"):
            question = "%s. Trigger %s (%s)." % (state["topic"], state["trigger"], TRIGGER_TEXT[state["trigger"]])
        else:
            question = "%s. Started by the %s without a trigger." % (
                state["topic"], "user" if state.get("startedBy") == "user" else "model")
        entries = bp.entry_map()
        rules = [r for r in metrics.get("rulesInScope") or [] if r in entries]
        try:
            event = audit_events.create_event(
                bp, "architecture", state["topic"], source="comparison:" + cid,
                areas=[a for a in state.get("areas") or [] if a in bp.specs], rules=rules,
                decisions=[record["decision"]], comparison=cid, today=day,
                sections={"question": question,
                          "result_rows": record_mod.event_result_rows(metrics, scoring_data),
                          "why": "\n".join(record_mod.why_lines(state, score_files)),
                          "comparison_link": "%s/result.md" % folder_rel,
                          "decision_link": "%s (%s)" % (record["decision"], record["decisionPath"])})
        except audit_events.AuditError as exc:
            raise ArchError(exc.code, exc.message, exc.ref)
        record["event"] = event.id
        record["eventPath"] = event.rel
        changed += event.changed
    state["record"] = record
    state["step"] = "done"
    changed.append(st.save_state(bp, state))
    changed += index_mod.regenerate(Blueprint(bp.root))
    return {"exitCode": 0, "comparison": cid, "step": "done", "record": record,
            "changed": sorted(set(changed)), "next": st.next_action(bp, state)}


# --- arch status ----------------------------------------------------------------------------------------------

def status(bp: Blueprint, cid: Optional[str] = None) -> Dict[str, Any]:
    ids = [cid] if cid else st.list_ids(bp)
    items = []
    for item in ids:
        try:
            state = st.load_state(bp, item)
        except ArchError:
            if cid:
                raise
            continue
        items.append({"id": state["id"], "topic": state.get("topic"), "step": state["step"],
                      "created": state.get("created"), "updated": state.get("updated"),
                      "viable": state.get("viable") or [], "excluded": state.get("excluded") or {},
                      "winner": (state.get("record") or {}).get("winner") or (state.get("scoring") or {}).get("winner"),
                      "decision": (state.get("record") or {}).get("decision"), "reason": state.get("reason"),
                      "models": state.get("models"), "next": st.next_action(bp, state),
                      "lines": st.summary_line(state)})
    return {"comparisons": items, "open": [i["id"] for i in items if i["step"] not in ("done", "blocked")]}
