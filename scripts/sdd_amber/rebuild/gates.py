"""The gate of every rebuild step (section 5.10.2). Gates are deterministic: they run checks and the test command,
never a model. A gate returns a :class:`Gate`; :mod:`.flow` moves the state.

* ``passed``      the step is finished
* ``failure``     the text handed to the agent in the next attempt
* ``stop``        the run stops at once with status ``blocked`` (no further attempts): the guard canary, a blocked
                  comparison
* ``repair``      (verify only) a failed verification is followed by a repair step
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any, Callable, Dict, List, Optional

from sdd_amber.arch import flow as arch_flow, state as arch_state
from sdd_amber.arch.state import ArchError
from sdd_amber.blueprint import config as cfg, golden as golden_parse, validate as validate_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.checks import apidiff, progress as checklist
from sdd_amber.platform.procs import run_command
from sdd_amber.rebuild import hashes, restore as restore_mod, testing
from sdd_amber.rebuild_config import model as config_model
from sdd_amber.runs import clock, engine

CANARY = ".amber/.guard-canary"
CANARY_TEXT = ("The guard self-test failed: writing %s was not denied, so the plugin's hooks are not active in this "
               "session (the plugin is not enabled for this directory, or hooks are disabled). Test protection would "
               "not work, so the rebuild stops. The CLI deleted the file. Enable the plugin and its hooks for this "
               "directory, then start /sdd-amber:rebuild again." % CANARY)
LINT_TIMEOUT = 10 * 60


class Gate:
    def __init__(self, passed: bool, failure: str = "", stop: bool = False, repair: bool = False,
                 changed: Optional[List[str]] = None, data: Optional[Dict[str, Any]] = None, rules: int = 0) -> None:
        self.passed = passed
        self.failure = failure
        self.stop = stop
        self.repair = repair
        self.changed = list(changed or [])
        self.data = data or {}
        self.rules = rules


def ok(**kwargs: Any) -> Gate:
    return Gate(True, **kwargs)


def fail(*lines: str, **kwargs: Any) -> Gate:
    return Gate(False, "\n".join(line for line in lines if line), **kwargs)


class Context:
    """What a gate needs: the blueprint, the run state, the current step, the parsed ``rebuild.md``."""

    def __init__(self, bp: Blueprint, state: Dict[str, Any], step: Dict[str, Any], config: Dict[str, Any],
                 trigger: Optional[str] = None) -> None:
        self.bp = bp
        self.state = state
        self.step = step
        self.config = config
        self.trigger = trigger

    @property
    def area(self) -> Optional[str]:
        return engine.area_id(self.step)

    def fresh(self) -> Blueprint:
        self.bp = Blueprint(self.bp.root)
        return self.bp


def _validation_errors(bp: Blueprint) -> List[str]:
    return ["%s (%s)" % (issue.message, issue.path or "") for issue in
            validate_mod.errors_of(validate_mod.validate(bp))]


# --- phase 0 -------------------------------------------------------------------------------------------------------

def gate_setup(ctx: Context) -> Gate:
    canary = ctx.bp.root / CANARY
    if canary.exists():
        try:
            canary.unlink()
        except OSError:
            pass
        return fail(CANARY_TEXT, stop=True, changed=[CANARY])
    problems = ["validation: " + e for e in _validation_errors(ctx.bp)]
    try:
        config = config_model.read(ctx.bp.root)
        problems += ["rebuild.md: " + p for p in config_model.semantic_problems(
            config, ctx.bp.area_folders, ctx.bp.layer_folders)]
    except config_model.ConfigError as exc:
        problems += ["rebuild.md: " + p for p in exc.problems]
    if problems:
        return fail("The setup gate failed:", *["- " + p for p in problems])
    comparison = ctx.state.setdefault("comparison", {})
    if ctx.trigger and not comparison.get("enabled"):
        comparison.update({"enabled": True, "trigger": ctx.trigger})
        for name in ("variants", "judge-1", "judge-2", "judge-3"):
            found = engine.step_by_id(ctx.state, name)
            if found is not None:
                engine.unskip_step(found)
    return ok()


# --- phase 1: comparison -------------------------------------------------------------------------------------------

def _comparison_id(ctx: Context) -> Optional[str]:
    return (ctx.state.get("comparison") or {}).get("id")


def _skip(ctx: Context, *names: str) -> None:
    for name in names:
        found = engine.step_by_id(ctx.state, name)
        if found is not None and found is not ctx.step:
            engine.skip_step(found)


def _record(ctx: Context, cid: str) -> Gate:
    try:
        result = arch_flow.run_record(ctx.fresh(), cid)
    except ArchError as exc:
        return fail("arch record %s failed: %s" % (cid, exc.message))
    ctx.state["comparison"]["decision"] = (result.get("record") or {}).get("decision")
    return ok(changed=result.get("changed") or [])


def _arch_step(ctx: Context, cid: str) -> str:
    return arch_state.load_state(ctx.bp, cid)["step"]


def gate_variants(ctx: Context) -> Gate:
    cid = _comparison_id(ctx)
    if not cid:
        return fail("no comparison was created; run `sdd-amber rebuild next` first")
    try:
        step = _arch_step(ctx, cid)
        if step in ("record", "done"):
            result = {"step": step, "changed": []}  # type: Dict[str, Any]
        else:
            result = arch_flow.run_metrics(ctx.bp, cid)
    except ArchError as exc:
        return fail("arch metrics %s: %s" % (cid, exc.message))
    if result["step"] == "judge":
        return ok(changed=result["changed"])
    if result["step"] in ("record", "done"):
        _skip(ctx, "judge-1", "judge-2", "judge-3")
        if result["step"] == "record":
            recorded = _record(ctx, cid)
            recorded.changed = result["changed"] + recorded.changed
            return recorded
        return ok()
    if result["step"] == "blocked":
        return fail("The architecture comparison %s is blocked:" % cid, *result.get("problems", []), stop=True,
                    changed=result["changed"])
    return fail("The variants of %s fail the checks (one repair attempt):" % cid,
                *["- " + p for p in result.get("problems", [])], changed=result["changed"])


def gate_judge(ctx: Context) -> Gate:
    cid = _comparison_id(ctx)
    if not cid:
        return fail("no comparison was created")
    number = int(ctx.step["id"].rsplit("-", 1)[1])
    try:
        state = arch_state.load_state(ctx.bp, cid)
    except ArchError as exc:
        return fail(exc.message)
    if state["step"] == "done":
        if number == 2 and not state.get("thirdPass"):
            _skip(ctx, "judge-3")
        return ok()
    if state["step"] == "record":
        if number == 1:
            return ok()
        _skip(ctx, "judge-3")
        return _record(ctx, cid)
    if state["step"] != "judge":
        return fail("comparison %s is at step %s" % (cid, state["step"]), stop=state["step"] == "blocked")
    folder = arch_state.comparison_dir(ctx.bp, cid)
    if number == 1:
        data, error = arch_state.read_json(folder / arch_state.score_file(1))
        if error or not isinstance(data, dict):
            return fail("%s/%s is missing or not valid JSON%s" % (ctx.bp.rel(folder), arch_state.score_file(1),
                                                                  (": " + error) if error else ""))
        return ok()
    try:
        result = arch_flow.run_score(ctx.bp, cid)
    except ArchError as exc:
        return fail("arch score %s: %s" % (cid, exc.message))
    if result["step"] == "blocked":
        return fail("The comparison %s is blocked." % cid, stop=True, changed=result["changed"])
    if result.get("thirdPassNeeded"):
        if number == 2:
            return ok(changed=result["changed"])
        return fail("the passes still disagree", changed=result["changed"])
    if result["exitCode"] != 0:
        lines = ["Score files were rejected or are missing; write them again:"]
        lines += ["- scores-%s.json: %s" % (n, "; ".join(p)) for n, p in sorted(result.get("rejected", {}).items())]
        lines += ["- scores-%d.json is missing" % n for n in result.get("missing", [])]
        return fail(*lines, changed=result["changed"])
    if number == 2:
        _skip(ctx, "judge-3")
    recorded = _record(ctx, cid)
    recorded.changed = result["changed"] + recorded.changed
    return recorded


# --- phase 1: architecture and skeleton ------------------------------------------------------------------------------

def gate_architecture(ctx: Context) -> Gate:
    bp = ctx.fresh()
    problems = []  # type: List[str]
    tech = bp.specs.get("tech")
    if tech is None or not [e for e in tech.rules if e.status != "removed" and not e.struck]:
        problems.append("layers/tech/spec.md has no rule that is not removed")
    config = bp.config
    area_paths = config.get("areaPaths") if isinstance(config.get("areaPaths"), dict) else {}
    for area in ctx.config["buildOrder"]:
        if not area_paths.get(area):
            problems.append("amber.json: areaPaths has no paths for area %s" % area)
    if not config.get("testPaths"):
        problems.append("amber.json: testPaths is empty")
    if not config.get("testCommand"):
        problems.append("amber.json: testCommand is not set")
    report = config.get("testReport")
    if not (isinstance(report, dict) and report.get("format") == "junit" and report.get("path")):
        problems.append("amber.json: testReport must be a JUnit report ({\"format\": \"junit\", \"path\": ...}); "
                        "a rebuild always runs in precise mode")
    if not isinstance(config.get("lintOnEdit"), bool):
        problems.append("amber.json: lintOnEdit is not set")
    rebuild = config.get("rebuild") if isinstance(config.get("rebuild"), dict) else {}
    if not rebuild.get("protectedPaths"):
        problems.append("amber.json: rebuild.protectedPaths is empty (name the test-runner configuration files)")
    if golden_parse.case_dirs(bp.behavior_dir) and not config.get("goldenCommand"):
        problems.append("amber.json: goldenCommand is not set although golden cases exist")
    if apidiff.contract_file(bp) is not None and not config.get("apiExportCommand"):
        problems.append("amber.json: apiExportCommand is not set although an API contract exists")
    problems += ["validation: " + e for e in _validation_errors(bp)]
    if problems:
        return fail("The architecture gate failed:", *["- " + p for p in problems])
    return ok(data={"trusted": cfg.project_commands(config)})  # kept field (api-77)


def gate_skeleton(ctx: Context) -> Gate:
    bp = ctx.fresh()
    run = testing.execute(bp)
    if run.unverified:
        return fail("the test command could not run: %s" % run.unverified)
    report = (bp.config.get("testReport") or {}).get("path")
    if run.report_problem:
        return fail("testCommand did not produce a parseable JUnit report at %s: %s" % (report, run.report_problem),
                    run.message if run.message != run.report_problem else "")
    files = hashes.store_protected(bp, ctx.state)
    return ok(data={"protected": files})


# --- phases 2 and 3 --------------------------------------------------------------------------------------------------

def _rule_state(ctx: Context, rule_ids: List[str], value: str) -> None:
    rules = ctx.state.get("rules") or {}
    for rule_id in rule_ids:
        if rule_id in rules:
            rules[rule_id]["state"] = value


def gate_red(ctx: Context) -> Gate:
    bp = ctx.fresh()
    area = ctx.area or ""
    run = testing.execute(bp)
    problem = testing.problem(run)
    if problem:
        return fail(problem)
    lines = []  # type: List[str]
    missing = testing.untagged(bp, run, area)
    if missing:
        lines.append("Rules of %s without a tagged test: %s" % (area, ", ".join(missing)))
    passed = [c for c in testing.area_cases(bp, run, area) if c["status"] == "passed"]
    if passed:
        lines.append("%d tagged test(s) of %s pass without code; a test that passes without code is invalid and "
                     "must be fixed: %s" % (len(passed), area, ", ".join(str(c["name"]) for c in passed[:20])))
    regressed = testing.regressions(run, ctx.state.get("passing") or [])
    if regressed:
        lines.append("Tests of earlier areas that passed before fail now: %s" % testing.describe_rules(run, regressed))
    if lines:
        return fail("The red proof of %s failed:" % area, *["- " + line for line in lines])
    files = hashes.store_area(bp, ctx.state, area)
    hashes.lock_files(bp, files)
    _rule_state(ctx, [e.id for e in testing.test_entries(bp, area)], "red")
    ctx.state["passing"] = sorted(testing.passing(run))
    return ok(changed=[".amber/.lock-tests"] if files else [], data={"locked": files},
              rules=len(testing.test_entries(bp, area)))


def _tick(ctx: Context, run: Any) -> List[str]:
    """Tick test items from the run, restore the original status of ticked rules; returns the changed files."""
    bp = ctx.bp
    result = checklist.tick(bp, run=run)
    ticked = [item.id for item in checklist.read_items(bp.root) if item.ticked]
    _rule_state(ctx, ticked, "done")
    changed = restore_mod.restore(bp, ctx.state, ticked)
    ctx.fresh()
    return ([".amber/rebuild-progress.md"] if result["ticked"] or result["unticked"] else []) + changed


def _fingerprint_lines(ctx: Context) -> List[str]:
    result = hashes.verify(ctx.bp, ctx.state)
    return ["Locked or protected files changed: %s" % ", ".join(hashes.failures(result))] if result.result == "fail" \
        else []


def gate_green(ctx: Context) -> Gate:
    bp = ctx.fresh()
    area = ctx.area or ""
    run = testing.execute(bp)
    problem = testing.problem(run) or (("no test results: %s" % run.report_problem) if run.report_problem else None)
    if problem:
        return fail(problem)
    lines = []  # type: List[str]
    failing = [e.id for e in testing.test_entries(bp, area) if run.outcome(e.id).state != "pass"]
    if failing:
        lines.append("%d tagged rule(s) of %s still fail: %s" % (len(failing), area, testing.describe_rules(
            run, failing)))
    regressed = testing.regressions(run, ctx.state.get("passing") or [])
    if regressed:
        lines.append("Previously passing tests fail now: %s" % testing.describe_rules(run, regressed))
    lines += _fingerprint_lines(ctx)
    if lines:
        return fail("The green gate of %s failed:" % area, *["- " + line for line in lines])
    changed = _tick(ctx, run)
    ctx.state["passing"] = sorted(testing.passing(run))
    return ok(changed=changed, rules=len(testing.test_entries(bp, area)))


def _still_green(ctx: Context, run: Any) -> List[str]:
    lines = []
    ticked = [i.id for i in checklist.read_items(ctx.bp.root) if i.ticked and i.kind == "test"]
    broken = [rule for rule in ticked if run.outcome(rule).state != "pass"]
    if broken:
        lines.append("Ticked rules fail now: %s" % testing.describe_rules(run, broken))
    regressed = [r for r in testing.regressions(run, ctx.state.get("passing") or []) if r not in broken]
    if regressed:
        lines.append("Previously passing tests fail now: %s" % testing.describe_rules(run, regressed))
    return lines


def gate_refactor(ctx: Context) -> Gate:
    bp = ctx.fresh()
    run = testing.execute(bp)
    problem = testing.problem(run)
    if problem:
        return fail(problem)
    lines = _still_green(ctx, run) + _fingerprint_lines(ctx)
    command = bp.config.get("lintCheckCommand")
    if command:
        outcome = run_command(command, cwd=str(bp.root), timeout=LINT_TIMEOUT)
        if not outcome.ok:
            tail = (outcome.stdout + outcome.stderr).strip().split("\n")[-20:]
            lines.append("lintCheckCommand failed (exit %s):\n%s" % (outcome.exit_code, "\n".join(tail)))
    if lines:
        return fail("The refactor gate failed:", *["- " + line for line in lines])
    ctx.state["passing"] = sorted(testing.passing(run))
    return ok()


def gate_repair(ctx: Context) -> Gate:
    bp = ctx.fresh()
    run = testing.execute(bp)
    problem = testing.problem(run)
    if problem:
        return fail(problem)
    lines = _still_green(ctx, run) + _fingerprint_lines(ctx)
    if lines:
        return fail("The repair broke something:", *["- " + line for line in lines])
    changed = _tick(ctx, run)
    ctx.state["passing"] = sorted(testing.passing(run))
    return ok(changed=changed)


# --- phases 5 to 7 -------------------------------------------------------------------------------------------------

def gate_verify(ctx: Context) -> Gate:
    from sdd_amber.rebuild import verify
    return verify.gate(ctx)


def _recent_inbox_files(ctx: Context, pattern: str, since: Optional[str]) -> List[str]:
    start = clock.parse(since)
    limit = (start - timedelta(seconds=2)).timestamp() if start else 0
    folder = ctx.bp.inbox_dir
    found = []
    if folder.is_dir():
        for path in sorted(folder.glob(pattern)):
            if path.is_file() and path.stat().st_mtime >= limit:
                found.append(ctx.bp.rel(path))
    return found


def gate_review(ctx: Context) -> Gate:
    """The reviewer wrote a valid findings file; the findings are sorted (rebuild-57, rebuild-58)."""
    from sdd_amber.implement import review as review_mod
    review, round_no = ctx.state["review"], int(ctx.step.get("round") or 1)
    found, problem = review_mod.load(ctx.bp.root, review_mod.findings_file(review, round_no))
    if not problem:
        entries = ctx.bp.entry_map()
        confirm = sorted(r for r in ctx.state.get("reviewRules") or {} if r in entries)
        problem = review_mod.verdict_problem(
            ctx.bp.root, review, review_mod.findings_file(review, round_no),
            review_mod.rules_to_check(ctx.bp.root, review, round_no, [], confirm), found or [])
    if problem:
        return fail("The review gate failed:", "- " + problem)
    review_mod.after_review(review, round_no, found or [])
    return ok(data={"findings": len(found or []), "toFix": len(review["open"])})


def gate_fix(ctx: Context) -> Gate:
    """The fix changed verified code: lint, tests and all hard checks again, with the recorded verdicts
    (rebuild-59)."""
    from sdd_amber.rebuild import verify
    gate = gate_refactor(ctx)
    if not gate.passed:
        return gate
    gate = verify.gate(ctx)
    gate.repair = False
    return gate


def gate_docs(ctx: Context) -> Gate:
    bp = ctx.fresh()
    lines = []  # type: List[str]
    if not (bp.root / "README.md").is_file():
        lines.append("README.md does not exist")
    assumptions = _recent_inbox_files(ctx, "rebuild-assumptions-*.md", ctx.state.get("startedAt"))
    if not assumptions:
        lines.append("inbox/rebuild-assumptions-<date>.md does not exist (write it even if there are no "
                     "assumptions)")
    run = testing.execute(bp)
    problem = testing.problem(run)
    if problem:
        lines.append(problem)
    else:
        lines += _still_green(ctx, run)
    lines += _fingerprint_lines(ctx)
    if lines:
        return fail("The documentation gate failed:", *["- " + line for line in lines])
    ctx.state["assumptions"] = assumptions
    return ok()


GATES = {
    "setup": gate_setup, "variants": gate_variants, "judge-1": gate_judge, "judge-2": gate_judge,
    "judge-3": gate_judge, "architecture": gate_architecture, "skeleton": gate_skeleton, "red": gate_red,
    "green": gate_green, "refactor": gate_refactor, "verify": gate_verify, "repair": gate_repair,
    "review": gate_review, "fix": gate_fix, "docs": gate_docs,
}  # type: Dict[str, Callable[[Context], Gate]]
