"""The gate of every implement step (section 5.12; implement-7 .. implement-11). Gates are deterministic: they run
the test command and compare, never a model. Reuses :class:`sdd_amber.rebuild.gates.Gate` and the test evaluation of
:mod:`sdd_amber.rebuild.testing`.

Precise mode (JUnit report) checks single test cases and regressions. Coarse mode (only the exit code of the test
command) cannot tell a regression from a red test of the current area, so the regression check is skipped there and
"none passes" means "the command fails".
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.checks import fingerprint
from sdd_amber.implement import locks
from sdd_amber.platform.testresults import PASS, TestRun, compile_tag_pattern, rules_in_text
from sdd_amber.rebuild import testing
from sdd_amber.rebuild.gates import Gate, fail, ok
from sdd_amber.runs import engine

__all__ = ["Gate", "Context", "GATES", "area_rules", "passing_rules"]


class Context:
    def __init__(self, bp: Blueprint, state: Dict[str, Any], step: Dict[str, Any]) -> None:
        self.bp = bp
        self.state = state
        self.step = step

    @property
    def area(self) -> str:
        return engine.area_id(self.step) or ""

    def fresh(self) -> Blueprint:
        self.bp = Blueprint(self.bp.root)
        return self.bp


def area_rules(state: Dict[str, Any], area: str) -> List[str]:
    """Rule IDs of the area in scope (testable, planned when the run started)."""
    return [r for r, item in (state.get("rules") or {}).items() if item.get("area") == "area:" + area]


def passing_rules(run: TestRun) -> List[str]:
    return sorted(testing.passing(run))


def _problem(run: TestRun) -> Optional[str]:
    if run.unverified:
        return "the tests could not run: %s" % run.unverified
    if run.report_problem:
        return "no usable test results: %s" % run.report_problem
    return None


def _cases(bp: Blueprint, run: TestRun, rules: List[str]) -> List[Dict[str, Any]]:
    """Report cases tagged with one of ``rules`` (precise mode)."""
    regex = compile_tag_pattern(bp.config.get("testRuleTagPattern"))
    wanted = set(rules)
    found = []
    for case in run.cases:
        tagged = rules_in_text(regex, case.name) or rules_in_text(regex, case.classname + "." + case.name)
        mine = [r for r in tagged if r in wanted]
        if mine:
            found.append({"name": case.full_name, "status": case.status, "rules": mine})
    return found


def _regressions(run: TestRun, state: Dict[str, Any]) -> List[str]:
    return testing.regressions(run, state.get("passing") or []) if run.mode == "precise" else []


def _locked_lines(ctx: Context) -> List[str]:
    problems = locks.changed_files(ctx.bp, ctx.state)
    return ["Locked test files changed: %s" % ", ".join(problems)] if problems else []


def gate_red(ctx: Context) -> Gate:
    bp = ctx.fresh()
    area = ctx.area
    rules = area_rules(ctx.state, area)
    run = testing.execute(bp)
    problem = _problem(run)
    if problem:
        return fail(problem)
    lines = []  # type: List[str]
    missing = [r for r in rules if r not in run.tags]
    if missing:
        lines.append("Rules of %s without a tagged test: %s" % (area, ", ".join(missing)))
    if run.mode == "precise":
        passed = [c for c in _cases(bp, run, rules) if c["status"] == "passed"]
        if passed:
            lines.append("%d tagged test(s) of %s pass without code; a test that passes before the code exists is "
                         "invalid and must be fixed: %s" % (len(passed), area, ", ".join(
                             str(c["name"]) for c in passed[:20])))
    else:
        passing = [r for r in rules if run.outcome(r).state == PASS]
        if passing:
            lines.append("The test command succeeds although no code exists yet for: %s" % ", ".join(passing))
    regressed = _regressions(run, ctx.state)
    if regressed:
        lines.append("Tests that passed before fail now: %s" % testing.describe_rules(run, regressed))
    lines += _locked_lines(ctx)
    if lines:
        return fail("The red proof of %s failed:" % area, *["- " + line for line in lines])
    files = [f for f in fingerprint.test_files_of_area(bp, area)]
    locked = locks.lock(bp, ctx.state, area, files)
    for rule_id in rules:
        ctx.state["rules"][rule_id]["state"] = "red"
    ctx.state["passing"] = passing_rules(run) if run.mode == "precise" else []
    return ok(changed=[".amber/.lock-tests"] if locked else [], data={"locked": files}, rules=len(rules))


def gate_green(ctx: Context) -> Gate:
    bp = ctx.fresh()
    area = ctx.area
    rules = area_rules(ctx.state, area)
    run = testing.execute(bp)
    problem = _problem(run)
    if problem:
        return fail(problem)
    lines = []  # type: List[str]
    failing = [r for r in rules if run.outcome(r).state != PASS]
    if failing:
        lines.append("%d tagged rule(s) of %s do not pass: %s" % (len(failing), area, testing.describe_rules(
            run, failing)))
    regressed = [r for r in _regressions(run, ctx.state) if r not in failing]
    if regressed:
        lines.append("Previously passing tests fail now: %s" % testing.describe_rules(run, regressed))
    lines += _locked_lines(ctx)
    if lines:
        return fail("The green gate of %s failed:" % area, *["- " + line for line in lines])
    ctx.state["passing"] = passing_rules(run) if run.mode == "precise" else []
    return ok(rules=len(rules))


def gate_docs(ctx: Context) -> Gate:
    bp = ctx.fresh()
    run = testing.execute(bp)
    problem = _problem(run)
    if problem:
        return fail(problem)
    lines = []  # type: List[str]
    blocked = bool(ctx.state.get("blocked"))
    done = [r for r, item in (ctx.state.get("rules") or {}).items() if item.get("state") == "done"]
    if run.mode == "precise" or not blocked:
        broken = [r for r in done if run.outcome(r).state != PASS]
        if broken:
            lines.append("Implemented rules fail now: %s" % testing.describe_rules(run, broken))
        regressed = [r for r in _regressions(run, ctx.state) if r not in broken]
        if regressed:
            lines.append("Previously passing tests fail now: %s" % testing.describe_rules(run, regressed))
    lines += _locked_lines(ctx)
    if lines:
        return fail("The documentation gate failed:", *["- " + line for line in lines])
    ctx.state["passing"] = passing_rules(run) if run.mode == "precise" else []
    return ok()


def gate_review(ctx: Context) -> Gate:
    """``6 review <n>``: the reviewer wrote a valid findings file (D00116). Sorting the findings happens after the
    pass (:func:`sdd_amber.implement.review.after_review`)."""
    from sdd_amber.implement import review as review_mod
    review = ctx.state.get("review")
    if not review:
        return ok()
    round_no = int(ctx.step.get("round") or 1)
    found, problem = review_mod.load(ctx.bp.root, review_mod.findings_file(review, round_no))
    if problem:
        return fail("The review gate failed:", "- " + problem,
                    '- write {"findings": [{"id", "severity": "high|medium|low", "rule", "file", "line", "problem", '
                    '"fix"}]} to that file (an empty list when nothing is wrong)')
    wanted = review_rules(ctx.bp, ctx.state, round_no)
    problem = review_mod.verdict_problem(ctx.bp.root, review, review_mod.findings_file(review, round_no), wanted, found or [])
    if problem:
        return fail("The review gate failed:", "- " + problem,
                    '- write "verdicts": [{"rule", "verdict": "met|not-met|unsure", "places": [{"file", "line", '
                    '"endLine"}]}] next to "findings" in that file')
    review_mod.after_review(review, round_no, found or [])
    return ok(data={"findings": len(found or []), "toFix": len(review["open"])})


def review_rules(bp: Blueprint, state: Dict[str, Any], round_no: int) -> List[str]:
    """The rules of this run that need a verdict in review round ``round_no``."""
    from sdd_amber.implement import review as review_mod
    entries = bp.entry_map()
    built = sorted(r for r, item in (state.get("rules") or {}).items() if item.get("state") == "done" and r in entries)
    confirm = sorted(r for r in state.get("reviewRules") or {} if r in entries and entries[r].status != "removed")
    return review_mod.rules_to_check(bp.root, state["review"], round_no, built, confirm)


def gate_strengthen(ctx: Context) -> Gate:
    """``strengthen``: the new tests pass, nothing regressed, locked tests are unchanged (implement-34)."""
    gate = gate_docs(ctx)
    if not gate.passed:
        return fail((gate.failure or "").replace("The documentation gate failed:", "The strengthen gate failed:", 1))
    return gate


def gate_fix(ctx: Context) -> Gate:
    """``7 fix <n>``: the same checks as the docs gate (implemented rules pass, no regression, locked tests unchanged)."""
    gate = gate_docs(ctx)
    if not gate.passed:
        return fail((gate.failure or "").replace("The documentation gate failed:", "The fix gate failed:", 1))
    return gate


def gate_tools(ctx: Context) -> Gate:
    """``tools`` (D00118): the project lint check (``lintCheckCommand``) exits 0 and the docs gate checks pass. On
    success the pending preset setup counts as done and the deferred settings (``lintOnEdit``) are switched on."""
    from sdd_amber.platform.procs import run_command
    from sdd_amber.presets import install as presets_install
    bp = ctx.fresh()
    command = bp.config.get("lintCheckCommand")
    if isinstance(command, list) and command:
        outcome = run_command([str(c) for c in command], cwd=str(bp.root), timeout=15 * 60)
        if not outcome.ok:
            tail = ((outcome.stdout or "") + "\n" + (outcome.stderr or "")).strip()[-1500:]
            return fail("The tools gate failed:", "- the lint check `%s` %s" % (
                " ".join(str(c) for c in command),
                "could not start: %s" % outcome.error if outcome.error else "exited with %s" % outcome.exit_code),
                *["    " + line for line in tail.split("\n")[-25:]])
    gate = gate_docs(ctx)
    if not gate.passed:
        return fail((gate.failure or "").replace("The documentation gate failed:", "The tools gate failed:", 1))
    changed = presets_install.setup_done(bp.root)
    return ok(changed=changed)


GATES = {"red": gate_red, "green": gate_green, "docs": gate_docs, "review": gate_review,
         "fix": gate_fix, "strengthen": gate_strengthen, "tools": gate_tools}  # type: Dict[str, Callable[[Context], Gate]]
