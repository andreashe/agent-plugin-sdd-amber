"""Test runs for the rebuild gates. A rebuild always runs in precise mode (JUnit report, rebuild-29)."""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Set

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.blueprint.spec import Entry
from sdd_amber.platform.testresults import PASS, TestRun, compile_tag_pattern, rules_in_text, run_tests


def execute(bp: Blueprint) -> TestRun:
    return run_tests(bp.root, bp.config)


def problem(run: TestRun) -> Optional[str]:
    """Why the run cannot be used for a gate at all (``None`` when it can)."""
    if run.unverified:
        return "the tests could not run: %s" % run.unverified
    if run.mode != "precise":
        return "a rebuild needs precise test results: configure testReport with a JUnit report in amber.json"
    return None


def test_entries(bp: Blueprint, area: str) -> List[Entry]:
    """Non-removed ``Verify: test`` rules and fixed requirements of an area."""
    item = bp.specs.get(area)
    if item is None:
        return []
    return [e for e in item.entries if e.status != "removed" and not e.struck and e.verify == "test"]


def untagged(bp: Blueprint, run: TestRun, area: str) -> List[str]:
    """Test rules of the area without a tagged test in the test files (text scan)."""
    return [e.id for e in test_entries(bp, area) if e.id not in run.tags]


def area_cases(bp: Blueprint, run: TestRun, area: str) -> List[Dict[str, object]]:
    """The report's test cases tagged with a rule of ``area``: ``[{"name", "status", "rules"}]``."""
    regex = compile_tag_pattern(bp.config.get("testRuleTagPattern"))
    found = []
    for case in run.cases:
        rules = rules_in_text(regex, case.name) or rules_in_text(regex, case.classname + "." + case.name)
        mine = [r for r in rules if bp.owner_of_rule(r) == area]
        if mine:
            found.append({"name": case.full_name, "status": case.status, "rules": mine})
    return found


def passing(run: TestRun) -> Set[str]:
    return {rule for rule, outcome in run.outcomes.items() if outcome.state == PASS}


def regressions(run: TestRun, before: Iterable[str]) -> List[str]:
    """Rules whose tagged tests all passed at an earlier gate and do not pass now."""
    now = passing(run)
    return sorted(rule for rule in before if rule not in now)


def describe_rules(run: TestRun, rules: Iterable[str]) -> str:
    parts = []
    for rule in rules:
        outcome = run.outcome(rule)
        parts.append("rule:%s (%s)" % (rule, outcome.reason or outcome.state))
    return ", ".join(parts)
