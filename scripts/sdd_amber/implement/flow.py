"""``implement start | next | advance | status | pause | resume | abort`` (sections 5.12, 8.4, 8.6.1).

The CLI moves the state; the model never decides which step is next. ``start`` checks the preconditions, creates the
run state and carries out ``0 setup``; ``next`` starts the current step and names the agent and model;
``advance`` runs the step's gate. ``promote`` and ``done`` are carried out by ``next`` itself. The engine is
:mod:`sdd_amber.runs`; this module is the counterpart of :mod:`sdd_amber.rebuild.flow`.
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional

from sdd_amber.audit import evidence, status as audit_status
from sdd_amber.blueprint import index as index_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.cli import promote as promote_mod
from sdd_amber.checks import locktests
from sdd_amber.implement import gates, locks, review as review_mod, scope as scope_mod, steps as steps_mod, strength as strength_mod
from sdd_amber.init import testsetup
from sdd_amber.presets import install as presets_install
from sdd_amber.inbox import ops as inbox_ops
from sdd_amber.machine import jsonio
from sdd_amber.rebuild import testing
from sdd_amber.runs import clock, engine, live, output as run_output, state as run_state
from sdd_amber.runs.state import RunError

KIND = "implement"
USER_PAUSE = "paused by the user"
ABORT_REASON = "aborted by the user"
ASSUMPTION_GLOB = "implement-assumption-*.md"
OPEN = ("running", "paused", "blocked")


# --- creating the run ----------------------------------------------------------------------------------------------

def _models(bp: Blueprint) -> Dict[str, Any]:
    models = bp.config.get("models") if isinstance(bp.config.get("models"), dict) else {}
    return {key: models.get(key) or "inherit" for key in ("tests", "implement", "review")}


def _assumption_signatures(bp: Blueprint) -> Dict[str, str]:
    found = {}  # type: Dict[str, str]
    if bp.inbox_dir.is_dir():
        for path in sorted(bp.inbox_dir.glob(ASSUMPTION_GLOB)):
            if path.is_file():
                found[bp.rel(path)] = hashlib.sha1(path.read_bytes()).hexdigest()
    return found


def refresh_assumptions(bp: Blueprint, state: Dict[str, Any]) -> None:
    """Count the assumption files this run wrote or extended (``counts.assumptions``; the list only grows)."""
    baseline = state.get("assumptionBaseline") or {}
    mine = set(state.get("assumptions") or [])
    for rel, signature in _assumption_signatures(bp).items():
        if baseline.get(rel) != signature:
            mine.add(rel)
    state["assumptions"] = sorted(mine)


def fold_assumptions(bp: Blueprint, state: Dict[str, Any]) -> List[str]:
    """Turn this run's assumption notes into decision records (``Origin: ai``) and archive the notes (D00113).

    The agents record where a rule left a point open and which best-practice reading they took. Those notes must not
    come back as inbox items and questions: the choice is made and written down as a decision. Returns the changed files.
    """
    import re
    from sdd_amber.blueprint.decision_ops import DecisionError, new_decision
    from sdd_amber.inbox import ops as inbox_ops_mod
    changed = []  # type: List[str]
    folded = []   # type: List[str]
    entry_map = bp.entry_map()
    for rel in list(state.get("assumptions") or []):
        path = bp.root / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        body = text
        match = re.match(r"(?s)---\n(.*?)\n---\n(.*)", text)
        areas = []  # type: List[str]
        if match:
            body = match.group(2).strip()
            found = re.search(r"(?m)^areas:\s*\[?([^\]\n]*)\]?\s*$", match.group(1))
            areas = [a.strip() for a in found.group(1).split(",") if a.strip()] if found else []
        rule_ids = sorted({r for r in re.findall(r"(?m)^#{1,4}\s+([a-z][a-z0-9-]*-F?\d+)\b", body) if r in entry_map})
        area = next((a for a in areas if a in bp.specs), None)
        if rule_ids or area:
            try:
                dpath, dchanged = new_decision(
                    bp, area, "Best-practice assumptions made while building %s (%s)" % (
                        area or ", ".join(rule_ids), clock.today()), origin="ai", rules=rule_ids)
            except DecisionError:
                dpath = None
            if dpath is not None:
                filled = dpath.read_text(encoding="utf-8")
                filled = filled.replace(
                    "## Context\n\n", "## Context\n\nWhere a rule left a point open, the implementing agents could not ask "
                    "and took the best-practice reading below. Nothing here was asked of the user.\n\n", 1)
                # the note's own headings sit below "## Decision": its title goes, every heading moves two levels down
                notes = re.sub(r"(?m)^#\s.*\n+", "", body, 1).strip()
                notes = re.sub(r"(?m)^(#{1,4})(\s)", lambda m: "#" * (len(m.group(1)) + 2) + m.group(2), notes)
                filled = filled.replace("## Decision\n\n", "## Decision\n\n%s\n\n" % notes, 1)
                filled = filled.replace("## Consequences\n\n", "## Consequences\n\nA reading that turns out to be wrong is changed by "
                                        "a note in the inbox and `/sdd-amber:resolve`.\n\n", 1)
                from sdd_amber.platform.fsio import atomic_write_text
                atomic_write_text(dpath, filled)
                changed += list(dchanged)
                folded.append(dpath.name.split("-", 1)[0])
        archived = inbox_ops_mod.archive(bp, [rel], False, bp.root)
        changed += archived["changed"]
    state["assumptionDecisions"] = folded
    return changed


def _feature_statuses(bp: Blueprint, rule_ids: List[str]) -> Dict[str, str]:
    wanted = set(rule_ids)
    entries, decisions = bp.entry_map(), bp.decision_map()
    return {view.event.effective_id: audit_status.feature_status_of(bp, view, entries, decisions)
            for view in audit_status.feature_views(bp) if wanted & set(view.rule_ids)}


def _baseline(bp: Blueprint) -> List[str]:
    """Rules whose tagged tests pass before anything is built (regression baseline; precise mode only)."""
    run = testing.execute(bp)
    if run.unverified or run.report_problem or run.mode != "precise":
        return []
    return gates.passing_rules(run)


def _create(bp: Blueprint, scope: scope_mod.Scope, area: Optional[str], feature: Optional[str],
            rules: List[str]) -> Dict[str, Any]:
    rule_map = {e.id: {"area": "area:" + name, "state": "planned"} for name in scope.areas for e in scope.rules[name]}
    rounds = steps_mod.review_rounds(bp.config)
    run_id = run_state.new_run_id(KIND)
    tools = bool(presets_install.pending_setup(bp.config))
    state = engine.new_state(KIND, "implement-state", steps_mod.build(scope.areas, rounds, tools,
                             strength_mod.settings(bp.config)["enabled"]), rule_map,
                             scope.refs, engine.max_attempts(bp.config), run_id)
    state["review"] = review_mod.new_state(run_id, rounds)
    # planned `Verify: review` rules: checked by the review loop, promoted at the end when no finding stays open
    state["reviewRules"] = {r: "planned" for r in scope.review_rules}
    state["reviewRules"].update({r: "recheck" for r in _outdated_reviews(bp)})
    state.update({"options": {"area": area, "feature": feature, "rules": rules}, "models": _models(bp),
                  "buildOrder": list(scope.areas), "events": list(scope.events), "skipped": scope.skipped,
                  "passing": _baseline(bp), "locked": {}, "lock": {"existed": None, "lockAll": False, "added": []},
                  "assumptionBaseline": _assumption_signatures(bp), "result": None,
                  "featuresBefore": _feature_statuses(bp, list(rule_map) + list(scope.review_rules)),
                  "summary": None})
    return state


def _outdated_reviews(bp: Blueprint) -> List[str]:
    """Built rules of the next release that would stop it for want of a verdict: reviewed rules without a current
    place, and rules the reviewer rejected. The reviewer looks at them again."""
    known = evidence.load(bp.root)["rules"]
    return [e.id for e in bp.all_entries() if e.status == "implemented" and e.since == "unreleased" and
            ((e.verify == "review" and evidence.outdated(bp.root, known.get(e.id) or {})) or
             (known.get(e.id) or {}).get("verdict") == "not-met")]


# --- output --------------------------------------------------------------------------------------------------------

def _inputs(bp: Blueprint, state: Dict[str, Any], step: Dict[str, Any]) -> Dict[str, Any]:
    area = engine.area_id(step)
    assumptions = ".amber/inbox/implement-assumption-%s.md" % clock.today()
    if step["id"] in ("red", "green") and area:
        texts = {e.id: e.text for e in bp.entry_map().values() if e.id in state["rules"]}
        return {"area": area, "rules": [{"id": r, "text": texts.get(r, "")} for r in gates.area_rules(state, area)],
                "testPaths": bp.config.get("testPaths") or [], "assumptionsFile": assumptions}
    if step["id"] == "tools":
        return {"setup": [dict(item, preset=entry["preset"]) for entry in presets_install.pending_setup(bp.config)
                          for item in entry["setup"]],
                "lintCheckCommand": bp.config.get("lintCheckCommand"), "lintRules": bp.config.get("lintRules") or [],
                "testPaths": bp.config.get("testPaths") or []}
    if step["id"] == "docs":
        return {"assumptionsFile": assumptions, "implemented": sorted(
            r for r, item in state["rules"].items() if item["state"] == "done"),
            "blocked": state.get("blocked") or []}
    review = state.get("review")
    if step["id"] == "review" and review:
        round_no = int(step.get("round") or 1)
        return {"round": round_no, "maxRounds": review["maxRounds"],
                "findingsFile": review_mod.findings_file(review, round_no),
                "implemented": sorted(r for r, item in state["rules"].items() if item["state"] == "done"),
                "alreadyFixed": [{"id": i["id"], "problem": i["problem"]} for i in _sent_findings(state)],
                "checkRules": _check_rules(bp, state),
                "verdictRules": gates.review_rules(bp, state, round_no),
                "testPaths": bp.config.get("testPaths") or []}
    if step["id"] == "strengthen":
        texts = {e.id: e.text for e in bp.entry_map().values()}
        return {"weak": [{"id": r, "text": texts.get(r, ""), "changedLines": spots}
                         for r, spots in sorted(((state.get("strength") or {}).get("weak") or {}).items())],
                "testPaths": bp.config.get("testPaths") or []}
    if step["id"] == "fix" and review:
        return {"round": int(step.get("round") or 1), "findings": [
            {k: i.get(k) for k in ("id", "severity", "rule", "file", "line", "problem", "fix")} for i in review["open"]],
            "testPaths": bp.config.get("testPaths") or []}
    return {}


def _check_rules(bp: Blueprint, state: Dict[str, Any]) -> List[Dict[str, str]]:
    """The planned ``Verify: review`` rules the reviewer checks (implement-26)."""
    entries = bp.entry_map()
    return [{"id": r, "text": entries[r].text, "spec": bp.rel(bp.specs[entries[r].spec_id].path)}
            for r in sorted(state.get("reviewRules") or {}) if r in entries and entries[r].status != "removed"]


def _sent_findings(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Findings already sent to a fix in earlier rounds."""
    return list((state.get("review") or {}).get("sent") or [])


def output(bp: Blueprint, state: Dict[str, Any], command: str, gate: Optional[gates.Gate] = None,
           gated: Optional[Dict[str, Any]] = None, changed: Optional[List[str]] = None,
           summary: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    body = run_output.base_body(KIND, state, command, lambda step: _inputs(bp, state, step),
                                steps_mod.instruction_path, gate, gated, changed)
    if summary is None and state["state"] in ("done", "aborted"):
        summary = state.get("summary")
    if summary is not None:
        body["summary"] = summary
    return run_output.document(body)


def _save(bp: Blueprint, state: Dict[str, Any]) -> List[str]:
    refresh_assumptions(bp, state)
    return [run_state.save(bp.root, state), ".amber/progress.json"]


def _require(bp: Blueprint) -> Dict[str, Any]:
    state = run_state.load(bp.root, KIND)
    if state is None:
        raise RunError("no-run", "no implement run exists in %s; start one with `sdd-amber implement start`" % bp.root)
    return state


# --- start ---------------------------------------------------------------------------------------------------------

def _precondition_error(error: scope_mod.PreconditionError) -> RunError:
    problems = error.problems
    code = problems[0][0] if len(problems) == 1 else "preconditions"
    message = "implement cannot start (nothing was changed):\n" + "\n".join("- %s" % text for _, text in problems)
    return RunError(code, message, exit_code=1)


def start(bp: Blueprint, area: Optional[str] = None, feature: Optional[str] = None,
          rules: Optional[List[str]] = None) -> Dict[str, Any]:
    rules = list(rules or [])
    existing = run_state.load(bp.root, KIND)
    completed = []  # type: List[Dict[str, Any]]
    setup = {"changed": []}  # type: Dict[str, Any]
    if existing is None or existing["state"] not in OPEN:
        setup = testsetup.configure(bp.root, use_tech_layer=True)
        # a language preset installed before the language was known gets its tools now (D00118)
        completed = presets_install.complete_pending(Blueprint(bp.root), clock.today())
        if setup["changed"] or completed:
            bp = Blueprint(bp.root)  # amber.json changed: read it again
    if existing is not None and existing["state"] in OPEN:
        if area or feature or rules:
            raise RunError("run-in-progress", "an implement run is %s; resume it with `sdd-amber implement start` "
                           "(no arguments) or end it with `sdd-amber implement abort` first" % existing["state"],
                           exit_code=1)
        if existing["state"] == "running":
            return output(bp, existing, "start")
        return resume(bp, "start")
    try:
        scope = scope_mod.check(bp, area, feature, rules, locktests.rebuild_in_progress(bp.root),
                                with_review=steps_mod.review_rounds(bp.config) > 0)
    except scope_mod.PreconditionError as exc:
        raise _precondition_error(exc)
    state = _create(bp, scope, area, feature, rules)
    engine.start_current(state)
    engine.pass_current(state, bp.root)
    changed = _save(bp, state)
    summary = {"areas": scope.areas, "rules": scope.rule_ids, "events": scope.events, "skipped": scope.skipped,
               "reviewRules": scope.review_rules, "baselinePassing": len(state["passing"])}
    if completed:
        summary["presetsCompleted"] = [{"preset": c["name"], "languages": c.get("languages") or [],
                                        "decision": c.get("decision")} for c in completed]
    if setup["changed"]:
        summary["testSetup"] = {"source": setup["source"], "testCommand": setup["testCommand"],
                                "testPaths": setup["testPaths"], "trusted": setup["trusted"]}
    return output(bp, state, "start", changed=changed, summary=summary)


# --- next ----------------------------------------------------------------------------------------------------------

def _block_area(bp: Blueprint, state: Dict[str, Any], step: Dict[str, Any], failure: str) -> List[str]:
    """The area of ``step`` is blocked: its rules stay planned, its remaining steps are skipped, the inbox says why."""
    area = engine.area_id(step) or ""
    for rule_id in gates.area_rules(state, area):
        if state["rules"][rule_id]["state"] != "done":
            state["rules"][rule_id]["state"] = "blocked"
    for other in state["steps"]:
        if engine.area_id(other) == area and other["state"] in ("pending", "failed"):
            other["state"] = "skipped"
    engine.continue_after_block(state)
    open_rules = [r for r in gates.area_rules(state, area) if state["rules"][r]["state"] == "blocked"]
    text = ("The implement run could not finish the area `%s`: step %s failed %d time(s) (limit %d).\n\n"
            "The rules %s stay planned. Their test files, if the red step passed, stay in place and stay locked "
            "until the run ends.\n\nLast failure:\n\n%s\n\nFix the cause (or change the rules with "
            "/sdd-amber:resolve), then run `/sdd-amber:implement --area %s` again."
            % (area, step["label"], step["failures"], state["maxAttempts"], ", ".join(open_rules) or "-",
               "\n".join("    " + line for line in (failure or "").split("\n")), area))
    try:
        path = inbox_ops.add_note(bp, text, "note", [area] if area in bp.specs else [], "implement")
        return [bp.rel(path)]
    except inbox_ops.InboxError:
        return []


def _after_loop_step(state: Dict[str, Any], step: Dict[str, Any]) -> None:
    """The review loop (D00116): after a review with findings to fix, a fix and the next review follow."""
    if state.get("review"):
        review_mod.continue_loop(state, step, steps_mod.step)


def _fail_step(bp: Blueprint, state: Dict[str, Any], step: Dict[str, Any], failure: str) -> List[str]:
    """Count a failed attempt of ``step``; block the area (or stop the run at ``docs``) after the last one."""
    outcome = engine.fail_current(state, failure)
    if outcome != "blocked":
        return []
    if step["id"] == "review":
        review_mod.skip_failed(state, step)
        return []
    if step["id"] == "strengthen":   # never blocks: the rules stay weak and are recorded (implement-35)
        state["blocked"] = [b for b in state.get("blocked") or [] if b.get("ref") != "step:%s" % step["label"]]
        step["state"] = "skipped"
        engine.continue_after_block(state)
        return []
    if step["id"] == "tools":
        # the tools could not be set up: the run goes on, the settings stay deferred, the summary says why
        lines = [line.strip("- ").strip() for line in (failure or "").split("\n") if line.strip()]
        state["toolsProblem"] = lines[1] if len(lines) > 1 and lines[0].endswith(":") else (lines[0] if lines else "")
        state["blocked"] = [b for b in state.get("blocked") or [] if b.get("ref") != "step:%s" % step["label"]]
        step["state"] = "skipped"
        engine.continue_after_block(state)
        return []
    if step["id"] == "fix":
        review_mod.give_up(state["review"], "the fix of round %s did not pass its gate" % step.get("round"))
        engine.stop_blocked(state, "%s blocked after %d failed attempts: %s" % (
            step["label"], step["failures"], engine.first_line(failure)))
        return []
    if step["id"] == "docs":
        engine.stop_blocked(state, "%s blocked after %d failed attempts: %s" % (
            step["label"], step["failures"], engine.first_line(failure)))
        return []
    return _block_area(bp, state, step, failure)


def _run_promote(bp: Blueprint, state: Dict[str, Any]) -> Dict[str, Any]:
    """``4 promote``: ``rules promote`` for the rules of the area that are green (implement-10)."""
    step = engine.start_current(state)
    area = engine.area_id(step) or ""
    entries = bp.entry_map()
    rule_ids = gates.area_rules(state, area)
    planned = [entries[r] for r in rule_ids if r in entries and entries[r].status == "planned"]
    result = promote_mod.promote(bp, planned, False)
    changed = list(result.changed)
    if result.promoted:
        changed += [p for p in index_mod.regenerate(Blueprint(bp.root)) if p not in changed]
    bp = Blueprint(bp.root)
    entries = bp.entry_map()
    for rule_id in rule_ids:
        if rule_id in entries and entries[rule_id].status != "planned":
            state["rules"][rule_id]["state"] = "done"
    left = [r for r in rule_ids if state["rules"][r]["state"] != "done"]
    if not left:
        engine.pass_current(state, bp.root, len(rule_ids))
        return {"gate": gates.ok(data={"promoted": result.promoted}), "step": step, "changed": changed}
    reasons = {item["rule"]: item["reason"] for item in result.not_promoted}
    failure = "\n".join(["The promotion of %s left rules planned:" % area] + [
        "- %s: %s" % (r, reasons.get(r, "tests did not pass")) for r in left])
    changed += _fail_step(bp, state, step, failure)
    return {"gate": gates.fail(failure), "step": step, "changed": changed}


def _run_strength(bp: Blueprint, state: Dict[str, Any]) -> None:
    """``strength`` (implement-33 .. implement-35): carried out by the CLI; weak rules go once to the test writer."""
    step = engine.start_current(state)
    earlier = state.get("strength")
    verdicts = (state.get("review") or {}).get("verdicts") or {}
    entries = bp.entry_map()
    if earlier:
        rules = sorted(earlier["weak"])
    else:
        rules = sorted(r for r, item in state["rules"].items() if item["state"] == "done" and
                       (verdicts.get(r) or {}).get("verdict") == "met" and r in entries)
    outcome = strength_mod.check(bp.root, bp.config, verdicts, rules)
    if earlier:
        # what the second check could not reach stays weak: only a noticed change clears a rule
        for rule_id in outcome["strong"]:
            earlier["weak"].pop(rule_id, None)
        earlier["strong"] = sorted(earlier["strong"] + outcome["strong"])
        earlier["problem"] = outcome["problem"] or earlier["problem"]
    else:
        state["strength"] = outcome
    engine.pass_current(state, bp.root)
    if not earlier and outcome["weak"]:
        engine.insert_before_current(state, steps_mod.step("strength", round_no=2))
        engine.insert_before_current(state, steps_mod.step("strengthen"))


def _weak_findings(state: Dict[str, Any]) -> None:
    """Rules that stay weak join the open findings of the run (implement-34)."""
    weak = (state.get("strength") or {}).get("weak") or {}
    for number, (rule_id, spots) in enumerate(sorted(weak.items()), 1):
        finding = {"id": "T%d" % number, "severity": "medium", "rule": rule_id, "file": spots[0]["file"],
                   "line": spots[0]["line"], "problem": "The tests of the rule do not notice when its code changes.",
                   "fix": "add a test that fails when this line is wrong", "reason": "still weak after a new test"}
        finding["fingerprint"] = review_mod.fingerprint(finding)
        state["review"]["unresolved"].append(finding)


def _finish_done(bp: Blueprint, state: Dict[str, Any]) -> List[str]:
    """The ``done`` step (implement-11, -17): remove this run's lock entries, summarise, set the run to done."""
    changed = []  # type: List[str]
    engine.start_current(state)
    if locks.unlock(bp, state):
        changed.append(".amber/.lock-tests")
    refresh_assumptions(bp, state)
    state["summary"] = summarise(bp, state)
    changed += fold_assumptions(bp, state)
    state["summary"]["assumptionDecisions"] = list(state.get("assumptionDecisions") or [])
    review = state.get("review")
    if review:
        _weak_findings(state)
        changed += review_mod.record_unresolved(Blueprint(bp.root), review, state.get("runId") or "",
                                                list(state["rules"]) + list(state.get("reviewRules") or {}))
        state["summary"]["review"] = dict(review_mod.counts(review) or {}, decision=review.get("decision"),
                                          low=len(review.get("low") or []))
        promoted, kept = review_mod.promote_reviewed(Blueprint(bp.root), state)
        changed += promoted["changed"]
        state["summary"]["reviewed"] = promoted["rules"]
        state["summary"]["reviewOpen"] = kept
        changed += [p for p in review_mod.record_evidence(Blueprint(bp.root), state) if p not in changed]
        if state.get("strength"):
            state["summary"]["testStrength"] = state["strength"]
        if promoted["rules"]:
            state["summary"]["features"] = summarise(Blueprint(bp.root), state)["features"]
    if state.get("toolsProblem"):
        state["summary"]["toolsProblem"] = state["toolsProblem"]
    engine.pass_current(state, bp.root)
    engine.finish(state, "done")
    return changed


def summarise(bp: Blueprint, state: Dict[str, Any]) -> Dict[str, Any]:
    """The final summary: rules now implemented, blocked areas, assumptions, features whose status changed."""
    before = state.get("featuresBefore") or {}
    after = _feature_statuses(bp, list(state["rules"]) + list(state.get("reviewRules") or {}))
    return {"implemented": sorted(r for r, item in state["rules"].items() if item["state"] == "done"),
            "stillPlanned": sorted(r for r, item in state["rules"].items() if item["state"] != "done"),
            "blocked": [dict(item) for item in state.get("blocked") or []],
            "assumptions": list(state.get("assumptions") or []),
            "features": [{"id": event_id, "from": before.get(event_id), "to": status}
                         for event_id, status in sorted(after.items()) if before.get(event_id) != status],
            "skipped": state.get("skipped") or []}


def next_step(bp: Blueprint) -> Dict[str, Any]:
    state = _require(bp)
    if state["state"] != "running":
        return output(bp, state, "next")
    changed = []  # type: List[str]
    gate = None  # type: Optional[gates.Gate]
    gated = None  # type: Optional[Dict[str, Any]]
    while True:
        step = engine.current_step(state)
        if step is None:
            engine.finish(state, "done")
            break
        if step["id"] == "promote":
            outcome = _run_promote(bp, state)
            bp = Blueprint(bp.root)
            gate, gated, changed = outcome["gate"], outcome["step"], changed + outcome["changed"]
            if state["state"] == "running" and engine.current_step(state) is not step and gate.passed:
                continue
            break
        if step["id"] in ("docs", "review") and not any(i["state"] == "done" for i in state["rules"].values()) and not (
                step["id"] == "review" and state.get("reviewRules")):
            engine.skip_step(step)
            engine.skip_to_active(state)
            continue
        if step["id"] == "strength":
            _run_strength(bp, state)
            bp = Blueprint(bp.root)
            continue
        if step["id"] == "done":
            changed += _finish_done(bp, state)
            break
        engine.start_current(state)
        break
    changed += _save(bp, state)
    return output(bp, state, "next", gate, gated, changed)


# --- advance -------------------------------------------------------------------------------------------------------

def advance(bp: Blueprint) -> Dict[str, Any]:
    state = _require(bp)
    if state["state"] != "running":
        raise RunError("run-not-running", "the implement run is %s%s; nothing to advance" % (
            state["state"], (" (%s)" % state["reason"]) if state.get("reason") else ""), exit_code=1)
    step = engine.current_step(state)
    if step is None or step["id"] not in gates.GATES:
        return next_step(bp)
    engine.start_current(state)
    ctx = gates.Context(bp, state, step)
    gate = gates.GATES[step["id"]](ctx)
    bp = ctx.fresh()
    changed = list(gate.changed)
    if gate.passed:
        engine.pass_current(state, bp.root, gate.rules)
        _after_loop_step(state, step)
    else:
        changed += _fail_step(bp, state, step, gate.failure)
    changed += _save(bp, state)
    return output(bp, state, "advance", gate, step, changed)


# --- status, pause, resume, abort ----------------------------------------------------------------------------------

def status(bp: Blueprint, full_rules: bool = False) -> Dict[str, Any]:
    _require(bp)
    return live.status_document(bp.root, KIND, full_rules) or {}


def pause(bp: Blueprint) -> Dict[str, Any]:
    state = _require(bp)
    if not engine.pause(state, USER_PAUSE):
        raise RunError("run-not-running", "the implement run is %s, not running" % state["state"], exit_code=1)
    return output(bp, state, "pause", changed=_save(bp, state))


def resume(bp: Blueprint, command: str = "resume") -> Dict[str, Any]:
    """Paused -> running; blocked -> running with the attempt counter of the blocked step reset. Without a run, or
    with a running one, nothing changes."""
    state = run_state.load(bp.root, KIND)
    if state is None:
        return jsonio.document("run-step", {
            "kind": KIND, "command": command, "status": None, "reason": "no implement run yet; "
            "`sdd-amber implement start` creates it", "step": None, "agent": None, "model": None, "modelAlias": None,
            "instructionFile": None, "instruction": None, "lastFailure": None, "inputs": {}, "gate": None,
            "result": None, "report": None, "progress": None, "changed": [], "then": "sdd-amber implement start"})
    if state["state"] not in ("paused", "blocked"):
        return output(bp, state, command)
    engine.resume(state)
    return output(bp, state, command, changed=_save(bp, state))


def abort(bp: Blueprint) -> Dict[str, Any]:
    """End the run, remove this run's lock entries, leave all rules as they are (implement-14)."""
    state = _require(bp)
    if state["state"] not in OPEN:
        raise RunError("run-not-open", "the implement run is %s; nothing to abort" % state["state"], exit_code=1)
    changed = []  # type: List[str]
    if locks.unlock(bp, state):
        changed.append(".amber/.lock-tests")
    refresh_assumptions(bp, state)
    state["summary"] = summarise(bp, state)
    engine.finish(state, "aborted", ABORT_REASON)
    return output(bp, state, "abort", changed=changed + _save(bp, state))
