"""Test result evaluation in precise and coarse mode (section 8.2), plus the rule-tag scan."""
from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from sdd_amber.platform import globbing, junit
from sdd_amber.platform.procs import RunResult, run_command
from sdd_amber.platform.trust import is_trusted

PASS, FAIL, UNTESTED = "pass", "fail", "untested"
DEFAULT_TAG_PATTERN = r"\[(?P<rule>[a-z][a-z0-9-]*-F?[0-9]+)\]"
TEST_TIMEOUT = 30 * 60
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox", ".mypy_cache", ".pytest_cache"}
_MAX_FILE = 2 * 1024 * 1024
_STALE_SLACK = 2.0  # seconds; file systems with coarse timestamps


class RuleOutcome:
    """Result for one rule: ``state`` is pass, fail or untested; ``tests`` are the tagged test names."""

    def __init__(self, rule: str, state: str, tests: Optional[List[str]] = None, reason: Optional[str] = None) -> None:
        self.rule = rule
        self.state = state
        self.tests = tests or []
        self.reason = reason

    @property
    def passed(self) -> bool:
        return self.state == PASS


class TestRun:
    """Outcome of :func:`run_tests`. ``unverified`` holds the reason when nothing could be checked."""
    __test__ = False  # not a unittest/pytest test class

    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.executed = False
        self.exit_code = None  # type: Optional[int]
        self.unverified = None  # type: Optional[str]
        self.outcomes = {}  # type: Dict[str, RuleOutcome]
        self.tags = {}  # type: Dict[str, List[Tuple[str, int]]]
        self.message = ""
        self.cases = []  # type: List[junit.TestCaseResult]   # precise mode: every test case of the report
        self.report_problem = None  # type: Optional[str]     # precise mode: report missing, stale or unreadable

    def outcome(self, rule: str) -> RuleOutcome:
        return self.outcomes.get(rule) or RuleOutcome(rule, UNTESTED, reason="no tagged test")


def compile_tag_pattern(pattern: Optional[str]) -> "re.Pattern[str]":
    """Compile ``testRuleTagPattern``; it must contain the named group ``rule``."""
    regex = re.compile(pattern or DEFAULT_TAG_PATTERN)
    if "rule" not in regex.groupindex:
        raise ValueError("testRuleTagPattern needs a named group 'rule'")
    return regex


def rules_in_text(regex: "re.Pattern[str]", text: str) -> List[str]:
    """All rule IDs tagged in ``text`` (finditer), with ``_`` translated to ``-``, in order, without repeats."""
    found = []  # type: List[str]
    for match in regex.finditer(text):
        rule = match.group("rule").replace("_", "-")
        if rule not in found:
            found.append(rule)
    return found


def scan_tags(root: Path, test_paths: Sequence[str], pattern: Optional[str]) -> Dict[str, List[Tuple[str, int]]]:
    """Scan the files matching ``test_paths`` for rule tags. Returns ``rule -> [(path, line), ...]``."""
    regex = compile_tag_pattern(pattern)
    tags = {}  # type: Dict[str, List[Tuple[str, int]]]
    if not test_paths:
        return tags
    root = Path(root)
    for current, dirs, files in os.walk(str(root)):
        dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS)
        for name in sorted(files):
            full = os.path.join(current, name)
            rel = os.path.relpath(full, str(root)).replace(os.sep, "/")
            if not globbing.match_any(test_paths, rel):
                continue
            try:
                if os.path.getsize(full) > _MAX_FILE:
                    continue
                with open(full, encoding="utf-8", errors="replace") as handle:
                    for number, line in enumerate(handle, 1):
                        for rule in rules_in_text(regex, line):
                            tags.setdefault(rule, []).append((rel, number))
            except OSError:
                continue
    return tags


def evaluate_cases(cases: Sequence[junit.TestCaseResult], regex: "re.Pattern[str]") -> Dict[str, RuleOutcome]:
    """Precise mode: map JUnit test cases to rules. A rule passes if it has at least one tagged test
    and every tagged test passed (no failure, error or skipped element)."""
    tagged = {}  # type: Dict[str, List[junit.TestCaseResult]]
    for case in cases:
        rules = rules_in_text(regex, case.name)
        if not rules:
            rules = rules_in_text(regex, case.classname + "." + case.name)
        for rule in rules:
            tagged.setdefault(rule, []).append(case)
    outcomes = {}  # type: Dict[str, RuleOutcome]
    for rule, items in tagged.items():
        names = [item.full_name for item in items]
        bad = [item for item in items if not item.passed]
        if bad:
            outcomes[rule] = RuleOutcome(rule, FAIL, names, "%d of %d tagged tests did not pass (%s)" % (
                len(bad), len(items), ", ".join(sorted(set(item.status for item in bad)))))
        else:
            outcomes[rule] = RuleOutcome(rule, PASS, names)
    return outcomes


def run_tests(root: Path, config: Dict[str, Any], check_trust: bool = True,
              runner: Callable[..., RunResult] = run_command) -> TestRun:
    """Run ``testCommand`` and evaluate the result.

    Precise mode when ``testReport`` is configured, otherwise coarse mode. Returns a run with
    ``unverified`` set (and nothing executed) when no command is configured or it is not trusted.
    """
    root = Path(root)
    report = config.get("testReport")
    run = TestRun("precise" if isinstance(report, dict) and report.get("path") else "coarse")
    regex = compile_tag_pattern(config.get("testRuleTagPattern"))
    run.tags = scan_tags(root, config.get("testPaths") or [], config.get("testRuleTagPattern"))
    command = config.get("testCommand")
    if not command:
        run.unverified = "no testCommand configured"
        return run
    if check_trust and not is_trusted(root, config):
        run.unverified = "project commands are not trusted (run: sdd-amber trust)"
        return run
    started = time.time()
    result = runner(command, cwd=str(root), timeout=TEST_TIMEOUT)
    run.executed = True
    run.exit_code = result.exit_code
    if result.timed_out:
        run.message = "test command timed out"
    elif result.error:
        run.message = result.error
    if run.mode == "coarse":
        for rule, places in run.tags.items():
            if result.exit_code == 0:
                run.outcomes[rule] = RuleOutcome(rule, PASS, ["%s:%d" % place for place in places[:3]])
            else:
                run.outcomes[rule] = RuleOutcome(rule, FAIL, ["%s:%d" % place for place in places[:3]],
                                                 "test command failed (coarse mode)")
        return run
    report_path = root / str(report["path"])
    reason = None
    cases = []  # type: List[junit.TestCaseResult]
    if not report_path.is_file():
        reason = "test report missing: %s" % report["path"]
    elif report_path.stat().st_mtime < started - _STALE_SLACK:
        reason = "test report is older than the test run: %s" % report["path"]
    else:
        try:
            cases = junit.parse_junit(report_path)
        except junit.JUnitError as exc:
            reason = "test report unreadable: %s" % exc
    if reason is not None:
        run.message = reason
        run.report_problem = reason
        for rule in run.tags:
            run.outcomes[rule] = RuleOutcome(rule, FAIL, [], reason)
        return run
    run.cases = cases
    run.outcomes = evaluate_cases(cases, regex)
    return run
