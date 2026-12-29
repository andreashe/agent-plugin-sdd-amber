"""The test strength check (implement-33 .. implement-35), off by default: do the tests of a rule notice when the code of
that rule changes?

The reviewer named the lines that fulfil a rule. In a temporary copy of the project one of these lines at a time is
changed (a comparison turned round, a number raised, ...) and the test command runs. The rule counts as *strong* as
soon as one change makes a tagged test fail and as *weak* when no tried change does; some changes make no difference,
so a single unnoticed one says nothing. The project itself is never touched.

Two runs come first: the untouched copy must pass, and the copy with a file made unreadable must not. Otherwise the
tests do not run in the copy, or use code from elsewhere, and the result would mean nothing.
"""
from __future__ import annotations

import os
import re
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from sdd_amber.platform import globbing
from sdd_amber.platform.testresults import PASS, TestRun, run_tests

DEFAULTS = {"mutations": 3, "maxMinutes": 5}
LIMITS = {"mutations": 10, "maxMinutes": 9}
_NO_CODE = (".md", ".txt", ".rst", ".json", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".lock", ".xml", ".csv", ".svg")
_COMMENT = re.compile(r"^\s*(?:#|//|/\*|\*|--|<!--|\"\"\"|''')")
_STRING = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|`[^`]*`")
_CHANGES = [(re.compile(pattern), new) for pattern, new in (
    (r"(?<![=!<>])==(?!=)", "!="), (r"!=(?!=)", "=="), (r"===", "!=="), (r"!==", "==="),
    (r"(?<=\s)<=(?=\s)", ">"), (r"(?<=\s)>=(?=\s)", "<"), (r"(?<=\s)<(?=\s)", ">="), (r"(?<=\s)>(?=\s)", "<="),
    (r"\bTrue\b", "False"), (r"\bFalse\b", "True"), (r"\btrue\b", "false"), (r"\bfalse\b", "true"),
    (r"&&", "||"), (r"\|\|", "&&"), (r"(?<=\s)and(?=\s)", "or"), (r"(?<=\s)or(?=\s)", "and"),
    (r"(?<=\s)\+(?=\s)", "-"), (r"(?<=\s)-(?=\s)", "+"), (r"(?<=\s)\*(?=\s)", "+"), (r"(?<=\s)/(?=\s)", "*"))]
_NUMBER = re.compile(r"(?<![\w.])\d+(?![\w.])")


def settings(config: Dict[str, Any]) -> Dict[str, Any]:
    section = config.get("implement") if isinstance(config.get("implement"), dict) else {}
    given = section.get("testStrength") if isinstance(section.get("testStrength"), dict) else {}
    found = {"enabled": given.get("enabled") is True}  # type: Dict[str, Any]
    for key, default in DEFAULTS.items():
        value = given.get(key, default)
        valid = isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= LIMITS[key]
        found[key] = value if valid else default
    return found


def change_line(line: str) -> Optional[str]:
    """``line`` with one meaningful change outside of texts and comments, or ``None``."""
    if _COMMENT.match(line):
        return None
    masked = _STRING.sub(lambda m: "\0" * len(m.group()), line)
    masked = re.sub(r"(?:\s#|//).*$", lambda m: "\0" * len(m.group()), masked)
    for pattern, new in _CHANGES:
        match = pattern.search(masked)
        if match:
            return line[:match.start()] + new + line[match.end():]
    match = _NUMBER.search(masked)
    if match:
        return line[:match.start()] + str(int(match.group()) + 1) + line[match.end():]
    return None


def candidates(root: Path, places: List[Dict[str, Any]], test_paths: List[str], limit: int
               ) -> List[Tuple[str, int, str]]:
    """``[(file, line number, changed line)]`` from the places of one rule, spread over the places."""
    per_place = []  # type: List[List[Tuple[str, int, str]]]
    for place in places:
        rel = place["file"]
        if rel.lower().endswith(_NO_CODE) or globbing.match_any(test_paths, rel):
            continue
        try:
            lines = (Path(root) / rel).read_text(encoding="utf-8").split("\n")
        except (OSError, UnicodeDecodeError):
            continue
        found = []
        for number in range(int(place["line"]), min(int(place["endLine"]), len(lines)) + 1):
            changed = change_line(lines[number - 1])
            if changed is not None:
                found.append((rel, number, changed))
        per_place.append(found)
    result = []  # type: List[Tuple[str, int, str]]
    while any(per_place) and len(result) < limit:
        for found in per_place:
            if found and len(result) < limit:
                item = found.pop(0)
                if item[:2] not in [r[:2] for r in result]:
                    result.append(item)
    return result


class _Changed:
    """Replace the content of a file in the copy and put the original back."""

    def __init__(self, path: Path, edit: Callable[[str], str]) -> None:
        self.path = path
        self.edit = edit

    def __enter__(self) -> None:
        self.original = self.path.read_bytes()
        self.path.write_bytes(self.edit(self.original.decode("utf-8")).encode("utf-8"))
        # interpreters cache compiled files by time and size; a change within the same second must still count
        stamp = time.time() + 2
        os.utime(str(self.path), (stamp, stamp))

    def __exit__(self, *_exc: Any) -> None:
        self.path.write_bytes(self.original)
        stamp = time.time() + 4
        os.utime(str(self.path), (stamp, stamp))


def _replace_line(number: int, new: str) -> Callable[[str], str]:
    def edit(text: str) -> str:
        lines = text.split("\n")
        lines[number - 1] = new + ("\r" if lines[number - 1].endswith("\r") and not new.endswith("\r") else "")
        return "\n".join(lines)
    return edit


def _report_in_copy(copy: Path, config: Dict[str, Any]) -> Any:
    """The report file inside the copy, ``None`` without a report, ``False`` when it lies elsewhere."""
    section = config.get("testReport")
    rel = section.get("path") if isinstance(section, dict) else None
    if not rel:
        return None
    path = (copy / rel).resolve()
    return path if copy.resolve() in path.parents else False


def _usable(run: TestRun) -> bool:
    return run.executed and not run.unverified and not run.report_problem


def _noticed(run: TestRun, rule: str) -> Optional[bool]:
    """Did a tagged test of ``rule`` fail? ``None``: the run says nothing (no usable report)."""
    if not _usable(run):
        return None
    return run.outcome(rule).state != PASS


def check(root: Path, config: Dict[str, Any], evidence: Dict[str, Dict[str, Any]], rules: List[str],
          tester: Callable[[Path, Dict[str, Any]], TestRun] = run_tests) -> Dict[str, Any]:
    """``{"strong": [ids], "weak": {id: [{"file", "line"}]}, "notChecked": {id: reason}, "problem": text|None}``"""
    options = settings(config)
    paths = [p for p in config.get("testPaths") or [] if isinstance(p, str)]
    result = {"strong": [], "weak": {}, "notChecked": {}, "problem": None}  # type: Dict[str, Any]
    plan = {}  # type: Dict[str, List[Tuple[str, int, str]]]
    for rule in rules:
        plan[rule] = candidates(root, (evidence.get(rule) or {}).get("places") or [], paths, options["mutations"])
        if not plan[rule]:
            result["notChecked"][rule] = "the named places have no line that can be changed"
    todo = [rule for rule in rules if plan[rule]]
    if not todo:
        return result

    def stop(reason: str) -> Dict[str, Any]:
        result["problem"] = reason
        done = set(result["strong"]) | set(result["weak"]) | set(result["notChecked"])
        result["notChecked"].update({rule: reason for rule in todo if rule not in done})
        return result

    deadline = time.monotonic() + options["maxMinutes"] * 60
    folder = tempfile.mkdtemp(prefix="sdd-amber-strength-")
    try:
        copy = Path(folder) / Path(root).resolve().name
        try:
            shutil.copytree(str(root), str(copy), symlinks=True, ignore=shutil.ignore_patterns(".git"))
        except (OSError, shutil.Error) as exc:
            return stop("the project could not be copied: %s" % str(exc)[:200])
        report = _report_in_copy(copy, config)
        if report is False:
            return stop("testReport points outside the project, so a copy cannot be tested on its own")

        def run_copy() -> TestRun:
            if report:   # a run that crashes must not be judged by the report of the run before
                try:
                    report.unlink()
                except OSError:
                    pass
            return tester(copy, config)

        started = time.monotonic()
        base = run_copy()
        needed = time.monotonic() - started
        failing = [rule for rule in todo if _noticed(base, rule) is not False]
        if failing:
            return stop("the tests do not pass in a copy of the project (%s)" % ", ".join(failing[:5]))
        first = plan[todo[0]][0][0]
        with _Changed(copy / first, lambda text: "@@@ sdd-amber strength check @@@\n" + text):
            broken = run_copy()
        if _usable(broken) and broken.outcome(todo[0]).state == PASS:
            return stop("the tests do not use the code of the copy (%s was made unreadable and they still pass)" % first)
        for rule in todo:
            tried = []
            for rel, number, changed in plan[rule]:
                if time.monotonic() + needed > deadline:
                    return stop("the time limit of %d minutes was reached" % options["maxMinutes"])
                with _Changed(copy / rel, _replace_line(number, changed)):
                    noticed = _noticed(run_copy(), rule)
                if noticed:
                    result["strong"].append(rule)
                    break
                if noticed is False:
                    tried.append({"file": rel, "line": number})
            else:
                if tried:
                    result["weak"][rule] = tried
                else:
                    result["notChecked"][rule] = "no changed version could be tested"
        return result
    finally:
        shutil.rmtree(folder, ignore_errors=True)
