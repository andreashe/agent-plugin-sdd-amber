"""``rebuild next | advance | status | pause | resume | clean`` (sections 5.10.1, 5.10.2, 8.4).

Only these functions move the rebuild state. ``next`` creates the state on the first call (from ``rebuild.md`` and
the seed of ``rebuild import``), starts the current step and says which agent runs it with which model;
``advance`` runs the step's gate. CLI-only steps (``1 pause``, ``done``) are carried out by ``next``.
"""
from __future__ import annotations

import os
import shutil
from typing import Any, Dict, List, Optional

from sdd_amber.arch import flow as arch_flow, state as arch_state
from sdd_amber.arch.state import ArchError
from sdd_amber.blueprint import config as cfg
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.blueprint.spec import RULE_ID_RE
from sdd_amber.checks import progress as checklist
from sdd_amber.implement import review as review_mod, steps as implement_steps
from sdd_amber.machine import jsonio
from sdd_amber.rebuild import gates, hashes, notes, steps as steps_mod, testing
from sdd_amber.rebuild_config import importer, model as config_model
from sdd_amber.runs import clock, engine, live, output as run_output, state as run_state
from sdd_amber.runs.state import RunError

KIND = "rebuild"
TOPIC = "overall architecture"
PAUSE_REASON = ("the software is not built yet: the design is ready and the run pauses because rebuild.md says "
                "pause-after-architect: yes; start /sdd-amber:rebuild again to build it")
USER_PAUSE = "paused by the user"
RUNTIME_FILES = ("rebuild-state.json", "rebuild-progress.md", "rebuild-verdicts.json")


def _config(bp: Blueprint) -> Dict[str, Any]:
    try:
        return config_model.read(bp.root)
    except config_model.ConfigError as exc:
        if exc.code == "rebuild-config-missing":
            raise RunError("rebuild-config-missing", "this project is not prepared for a rebuild; nothing was "
                           "changed. 1. In the old project run /sdd-amber:rebuild-export. 2. Copy the content of its "
                           "folder .amber/rebuild/export into .amber/rebuild/import of this project. 3. Run "
                           "/sdd-amber:rebuild-import here, then /sdd-amber:rebuild.", "file:.amber/rebuild.md")
        raise RunError("rebuild-config", "rebuild.md is invalid: " + "; ".join(exc.problems[:10]),
                       "file:.amber/rebuild.md")


def _max_attempts(bp: Blueprint) -> int:
    return engine.max_attempts(bp.config)


def _rules_from_checklist(bp: Blueprint) -> Dict[str, Dict[str, Any]]:
    rules = {}  # type: Dict[str, Dict[str, Any]]
    for item in checklist.read_items(bp.root):
        if item.kind in ("test", "review") and RULE_ID_RE.fullmatch(item.id):
            prefix = "area:" if item.section in bp.area_folders else "layer:"
            rules[item.id] = {"area": prefix + item.section, "state": "done" if item.ticked else "planned"}
    return rules


def create(bp: Blueprint) -> Dict[str, Any]:
    """Create the run state from ``rebuild.md`` (rebuild-4) and generate ``rebuild-progress.md`` (rebuild-13)."""
    config = _config(bp)
    seed = run_state.read_raw(bp.root, KIND) or {}
    comparison = config_model.tech_free(config)
    order = [a for a in config["buildOrder"] if a in bp.area_folders]
    checklist.generate(bp, order, config_model.keep_layers(config))
    state = engine.new_state(KIND, "rebuild-state", steps_mod.build(dict(config, buildOrder=order), comparison),
                             _rules_from_checklist(bp), [{"ref": "area:" + a} for a in order], _max_attempts(bp),
                             run_state.new_run_id(KIND))
    state.update({"originalStatus": seed.get("originalStatus") or {}, "sourceInbox": seed.get("sourceInbox") or [],
                  "result": None, "options": config["options"],
                  "models": config["models"], "layers": config["layers"], "buildOrder": order,
                  "comparison": {"enabled": comparison, "trigger": None, "id": None, "decision": None},
                  "passing": [], "fingerprints": {}, "report": None, "review": None, "event": None})
    return state


# --- output --------------------------------------------------------------------------------------------------------

# the steps that receive the files the user added to the import folder (rebuild-49)
MATERIAL_STEPS = ("variants", "architecture", "skeleton", "red", "green", "docs")


def _inputs(bp: Blueprint, state: Dict[str, Any], step: Dict[str, Any]) -> Dict[str, Any]:
    inputs = _step_inputs(bp, state, step)
    if step["id"] in MATERIAL_STEPS:
        inputs["material"] = importer.material(bp.root)
    return inputs


def _step_inputs(bp: Blueprint, state: Dict[str, Any], step: Dict[str, Any]) -> Dict[str, Any]:
    sid = step["id"]
    area = engine.area_id(step)
    cid = (state.get("comparison") or {}).get("id")
    if sid == "setup":
        return {"canary": gates.CANARY}
    if sid in steps_mod.COMPARISON_STEPS and cid:
        try:
            cstate = arch_state.load_state(bp, cid)
            return {"comparison": cid, "folder": bp.rel(arch_state.comparison_dir(bp, cid)),
                    "rubric": arch_state.RUBRIC, "next": arch_state.next_action(bp, cstate)}
        except ArchError:
            return {"comparison": cid}
    if sid == "architecture":
        options = state.get("options") or {}
        return {"comparison": cid, "decision": (state.get("comparison") or {}).get("decision"),
                "buildOrder": state.get("buildOrder") or [], "oldCode": options.get("oldCode"),
                "source": options.get("source") if options.get("oldCode") == "reference-only" else None}
    if sid in ("red", "green") and area:
        return {"area": area, "rules": [e.id for e in testing.test_entries(bp, area)],
                "testDoubtFile": ".amber/inbox/rebuild-test-doubt-%s.md" % area}
    if sid == "verify":
        from sdd_amber.rebuild import verify
        return {"verdicts": verify.VERDICTS,
                "items": verify.required_verdicts(bp, state, state.get("buildOrder") or [])}
    if sid == "repair":
        failed = engine.step_by_id(state, "verify")
        return {"failures": (failed or {}).get("lastFailure"), "report": state.get("report")}
    review = state.get("review")
    if sid == "review" and isinstance(review, dict):
        round_no, entries = int(step.get("round") or 1), bp.entry_map()
        return {"round": round_no, "maxRounds": review["maxRounds"],
                "findingsFile": review_mod.findings_file(review, round_no),
                "implemented": sorted(r for r, item in state["rules"].items() if item["state"] == "done"),
                "alreadyFixed": [{"id": i["id"], "problem": i["problem"]} for i in review["sent"]],
                "checkRules": [{"id": r, "text": entries[r].text, "spec": bp.rel(bp.specs[entries[r].spec_id].path)}
                               for r in review_mod.rules_to_check(
                                   bp.root, review, round_no, [],
                                   sorted(r for r in state.get("reviewRules") or {} if r in entries))],
                "report": state.get("report")}
    if sid == "fix" and isinstance(review, dict):
        return {"round": step.get("round"), "testPaths": bp.config.get("testPaths") or [], "findings": [
            {k: i.get(k) for k in ("id", "severity", "rule", "file", "line", "problem", "fix")}
            for i in review["open"]]}
    if sid == "docs":
        return {"assumptionsFile": notes.default_file(),
                "report": state.get("report")}
    return {}


def pause_summary(bp: Blueprint) -> Dict[str, Any]:
    """What the orchestrator presents at the pause after architecture (rebuild-52)."""
    tech = bp.specs.get("tech")
    rules = [{"id": e.id, "text": e.text} for e in (tech.rules if tech else []) if e.status != "removed"]
    decisions = [{"id": d.effective_id, "title": d.title, "path": bp.rel(d.path)} for d in bp.decisions
                 if d.owner == "tech" and not d.superseded_by]
    return {"technology": rules, "decisions": decisions, "areaPaths": bp.config.get("areaPaths") or {},
            "commands": cfg.project_commands(bp.config), "testReport": bp.config.get("testReport"),
            "protectedPaths": (bp.config.get("rebuild") or {}).get("protectedPaths") or []}


def output(bp: Blueprint, state: Dict[str, Any], command: str, gate: Optional[gates.Gate] = None,
           gated: Optional[Dict[str, Any]] = None, changed: Optional[List[str]] = None) -> Dict[str, Any]:
    body = run_output.base_body(KIND, state, command, lambda step: _inputs(bp, state, step),
                                steps_mod.instruction_path, gate, gated, changed)
    if state["state"] == "paused" and state.get("reason") == PAUSE_REASON:
        body["summary"] = pause_summary(bp)
    elif state["state"] == "done" and isinstance(state.get("summary"), dict):
        body["summary"] = state["summary"]
    return run_output.document(body)


# --- next ------------------------------------------------------------------------------------------------------------

def _start_comparison(bp: Blueprint, state: Dict[str, Any]) -> List[str]:
    info = state["comparison"]
    if info.get("id"):
        return []
    order = state.get("buildOrder") or []
    entries = [e for a in order for e in (bp.specs[a].entries if a in bp.specs else [])
               if e.status != "removed" and not e.struck]
    result = arch_flow.new_comparison(bp, TOPIC, order, [e.id for e in entries], trigger=info.get("trigger"),
                                      force=True)
    info["id"] = result["comparison"]
    return result["changed"]


def _finish_done(bp: Blueprint, state: Dict[str, Any]) -> List[str]:
    """The ``done`` step: collect the notes of the run (rebuild-54), place the changelog (rebuild-53), audit event,
    remove ``.lock-tests``, status done (rebuild-38)."""
    from sdd_amber.audit import events as audit_events
    changed = []  # type: List[str]
    engine.start_current(state)
    changed += _finish_review(bp, state)
    bp = Blueprint(bp.root)
    changed += notes.collect(bp, state) + importer.place_changelog(bp.root)
    if not state.get("event"):
        options = state.get("options") or {}
        config = _config(bp)
        comparison = state.get("comparison") or {}
        decisions = [comparison["decision"]] if comparison.get("decision") else []
        layer_lines = "\n".join(["- behavior: keep (always)"] + [
            "- layers/%s: %s" % (name, value) for name, value in (state.get("layers") or {}).items()])
        model_lines = "\n".join("- %s: %s" % (key, value) for key, value in (state.get("models") or {}).items())
        try:
            event = audit_events.create_event(
                bp, "rebuild", "Rebuild from %s" % os.path.basename(str(options.get("source", "")).rstrip("/\\")),
                source="rebuild", areas=[a for a in state.get("buildOrder") or [] if a in bp.specs],
                decisions=[d for d in decisions if d in bp.decision_map()],
                comparison=comparison.get("id") if comparison.get("id") else None,
                summary="Rebuilt from %s (version %s) with the result %s." % (
                    options.get("source"), config.get("sourceVersion") or "?", state.get("result") or "unknown"),
                sections={"layer_lines": layer_lines, "model_lines": model_lines,
                          "verification_result": state.get("result") or "unknown",
                          "report_path": state.get("report") or "\u2014"})
        except audit_events.AuditError as exc:
            raise RunError(exc.code, "the rebuild audit event could not be created: %s" % exc.message, exc.ref, 1)
        state["event"] = event.id
        changed += event.changed
        run_state.save(bp.root, state)
    if hashes.unlock(bp):
        changed.append(".amber/.lock-tests")
    engine.pass_current(state, bp.root)
    engine.finish(state, "done")
    return changed


def _prepare_review(bp: Blueprint, state: Dict[str, Any]) -> None:
    """Set up the review loop when its first step is reached (also for a run started by an older version)."""
    step = engine.current_step(state)
    if step is None or step["id"] != "review" or isinstance(state.get("review"), dict):
        return
    rounds = implement_steps.review_rounds(bp.config)
    if rounds < 1:
        engine.skip_step(step)
        engine.skip_to_active(state)
        return
    state["review"] = review_mod.new_state(state.get("runId") or "rebuild", rounds)
    state["reviewRules"] = {e.id: "planned" for e in bp.all_entries() if e.status == "planned" and not e.struck and
                            e.verify == "review" and e.id not in state["rules"]}


def _finish_review(bp: Blueprint, state: Dict[str, Any]) -> List[str]:
    """Record what stays open as a decision and promote the rules the reviewer checked (rebuild-58, rebuild-60)."""
    review = state.get("review")
    if not isinstance(review, dict) or state.get("summary"):
        return []
    changed = review_mod.record_unresolved(bp, review, state.get("runId") or "", list(state["rules"]), KIND)
    promoted, kept = review_mod.promote_reviewed(Blueprint(bp.root), state)
    state["summary"] = {"review": dict(review_mod.counts(review) or {}, decision=review.get("decision"),
                                       low=len(review["low"])),
                        "reviewed": promoted["rules"], "reviewOpen": kept}
    changed += review_mod.record_evidence(Blueprint(bp.root), state)
    run_state.save(bp.root, state)
    return changed + promoted["changed"]


def _nothing_to_build(bp: Blueprint, area: str) -> bool:
    """No rule, fixed requirement, golden case, contract or attachment in the area."""
    item = bp.specs.get(area)
    if item is None or any(e.status != "removed" and not e.struck for e in item.entries):
        return False
    folder = item.path.parent
    return not any(p.is_file() and p != item.path and folder / "decisions" not in p.parents
                   for p in folder.rglob("*"))


def _skip_empty_areas(bp: Blueprint, state: Dict[str, Any]) -> None:
    """Skip the test and code steps of areas without content (rebuild-55)."""
    step = engine.current_step(state)
    while step is not None and step["id"] in ("red", "green") and step["state"] == "pending" and \
            _nothing_to_build(bp, engine.area_id(step) or ""):
        step["state"] = "skipped"
        engine.skip_to_active(state)
        step = engine.current_step(state)


def next_step(bp: Blueprint) -> Dict[str, Any]:
    changed = []  # type: List[str]
    state = run_state.load(bp.root, KIND)
    if state is None:
        state = create(bp)
        changed.append(".amber/rebuild-progress.md")
    if state["state"] != "running":
        return output(bp, state, "next")
    _skip_empty_areas(bp, state)
    _prepare_review(bp, state)
    step = engine.current_step(state)
    if step is None:
        engine.finish(state, "done")
    elif step["id"] == "pause":
        engine.start_current(state)
        engine.pause(state, PAUSE_REASON)
    elif step["id"] == "done":
        changed += _finish_done(bp, state)
        bp = Blueprint(bp.root)
    else:
        if step["id"] == "variants":
            try:
                changed += _start_comparison(bp, state)
            except ArchError as exc:
                raise RunError(exc.code, "the architecture comparison could not be created: %s" % exc.message,
                               exc.ref, 1)
        engine.start_current(state)
    changed.append(run_state.save(bp.root, state))
    return output(bp, state, "next", changed=changed + [".amber/progress.json"])


# --- advance ---------------------------------------------------------------------------------------------------------

def advance(bp: Blueprint, trigger: Optional[str] = None) -> Dict[str, Any]:
    state = run_state.load(bp.root, KIND)
    if state is None:
        raise RunError("no-run", "no rebuild run exists yet; run `sdd-amber rebuild next` first")
    if state["state"] != "running":
        raise RunError("run-not-running", "the rebuild is %s%s; nothing to advance" % (
            state["state"], (" (%s)" % state["reason"]) if state.get("reason") else ""), exit_code=1)
    step = engine.current_step(state)
    if step is None or step["id"] in ("pause", "done"):
        return next_step(bp)
    if trigger is not None and step["id"] != "setup":
        raise RunError("usage", "--trigger is accepted only at the setup step", exit_code=2)
    engine.start_current(state)
    try:
        config = config_model.read(bp.root)
        problem = None
    except config_model.ConfigError as exc:
        config, problem = None, "rebuild.md is invalid: " + "; ".join(exc.problems[:10])
    ctx = gates.Context(bp, state, step, config or {}, trigger)
    if problem and step["id"] != "setup":
        gate = gates.fail(problem)
    else:
        gate = gates.GATES[step["id"]](ctx)
    bp = ctx.fresh()
    if gate.passed:
        engine.pass_current(state, bp.root, gate.rules)
        if isinstance(state.get("review"), dict):
            review_mod.continue_loop(state, step, steps_mod.step)
        _skip_empty_areas(bp, state)
        _prepare_review(bp, state)
    elif gate.stop:
        engine.fail_current(state, gate.failure, max_attempts=10 ** 6)
        engine.block_current(state, gate.failure)
        engine.stop_blocked(state, "%s blocked: %s" % (step["label"], engine.first_line(gate.failure)))
    else:
        outcome = engine.fail_current(state, gate.failure)
        if outcome == "retry" and gate.repair:
            engine.insert_before_current(state, steps_mod.step("repair"))
        elif outcome == "blocked":
            if step["id"] == "green":
                gates._rule_state(ctx, [r for r, item in state["rules"].items()
                                        if item["area"] == "area:%s" % engine.area_id(step)
                                        and item["state"] != "done"], "blocked")
                engine.continue_after_block(state)
            elif step["id"] == "review":
                review_mod.skip_failed(state, step)
            else:
                engine.stop_blocked(state, "%s blocked after %d failed attempts: %s" % (
                    step["label"], step["failures"], engine.first_line(gate.failure)))
    changed = gate.changed + [run_state.save(bp.root, state), ".amber/progress.json"]
    return output(bp, state, "advance", gate, step, changed)


# --- status, pause, resume, clean ------------------------------------------------------------------------------------

def _require(bp: Blueprint) -> Dict[str, Any]:
    state = run_state.load(bp.root, KIND)
    if state is None:
        raise RunError("no-run", "no rebuild run exists in %s" % bp.root)
    return state


def status(bp: Blueprint, full_rules: bool = False) -> Dict[str, Any]:
    _require(bp)
    document = live.status_document(bp.root, KIND, full_rules) or {}
    return document


def pause(bp: Blueprint) -> Dict[str, Any]:
    state = _require(bp)
    if not engine.pause(state, USER_PAUSE):
        raise RunError("run-not-running", "the rebuild is %s, not running" % state["state"], exit_code=1)
    changed = [run_state.save(bp.root, state), ".amber/progress.json"]
    return output(bp, state, "pause", changed=changed)


def resume(bp: Blueprint) -> Dict[str, Any]:
    """Paused -> running (a finished pause step is closed); blocked -> running with the counter reset (rebuild-10).
    Without a run, or with a running one, nothing changes."""
    state = run_state.load(bp.root, KIND)
    if state is None:
        return jsonio.document("run-step", {"kind": KIND, "command": "resume", "status": None,
                                            "reason": "no rebuild run yet; `sdd-amber rebuild next` creates it",
                                            "step": None, "agent": None, "model": None, "modelAlias": None,
                                            "instructionFile": None, "instruction": None, "lastFailure": None,
                                            "inputs": {}, "gate": None, "result": None, "report": None,
                                            "progress": None, "changed": [], "then": "sdd-amber rebuild next"})
    if state["state"] not in ("paused", "blocked"):
        return output(bp, state, "resume")
    engine.resume(state)
    step = engine.current_step(state)
    if step is not None and step["id"] == "pause" and step["state"] == "running":
        engine.pass_current(state, bp.root)
    changed = [run_state.save(bp.root, state), ".amber/progress.json"]
    return output(bp, state, "resume", changed=changed)


def clean(bp: Blueprint) -> Dict[str, Any]:
    """Move the runtime files of a finished rebuild to ``inbox/archive/<date>/`` (rebuild-39)."""
    state = _require(bp)
    if state["state"] not in ("done", "aborted"):
        raise RunError("run-not-finished", "the rebuild is %s; only a finished rebuild can be cleaned" %
                       state["state"], exit_code=1)
    folder = bp.inbox_dir / "archive" / clock.today()
    folder.mkdir(parents=True, exist_ok=True)
    moved = []
    for name in RUNTIME_FILES:
        source = bp.amber / name
        if not source.is_file():
            continue
        target = folder / name
        counter = 2
        while target.exists():
            stem, dot, ext = name.partition(".")
            target = folder / ("%s-%d.%s" % (stem, counter, ext))
            counter += 1
        shutil.move(str(source), str(target))
        moved += [bp.rel(source), bp.rel(target)]
    return jsonio.document("command-result", {"command": "rebuild clean", "result": "ok", "changed": moved})
