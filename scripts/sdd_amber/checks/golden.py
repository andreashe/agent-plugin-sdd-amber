"""``golden``: run every golden case through the adapter ``goldenCommand`` and compare (section 3.5, 8.4)."""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from sdd_amber.blueprint import golden as golden_parse
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.checks.result import FAIL, PASS, UNVERIFIED, CheckResult
from sdd_amber.platform.fsio import read_text_lf
from sdd_amber.platform.procs import RunResult, run_command
from sdd_amber.platform.trust import is_trusted

TIMEOUT = 10 * 60


def compare(mode: str, expected: bytes, actual: bytes) -> Optional[str]:
    """``None`` when equal under ``mode`` (bytes, text, json), otherwise a short description of the difference."""
    if mode == "bytes":
        return None if expected == actual else "output differs byte for byte (%d bytes expected, %d found)" % (
            len(expected), len(actual))
    if mode == "text":
        def norm(data: bytes) -> str:
            return data.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
        return None if norm(expected) == norm(actual) else "text differs after normalizing line endings"
    if mode == "json":
        try:
            left = json.loads(expected.decode("utf-8-sig"))
        except ValueError as exc:
            return "expected file is not valid JSON: %s" % exc
        try:
            right = json.loads(actual.decode("utf-8-sig"))
        except ValueError as exc:
            return "actual output is not valid JSON: %s" % exc
        return None if left == right else "JSON data differs"
    return "unknown compare mode %r" % mode


def substitute(command: List[str], case_dir: Path, actual: Path) -> List[str]:
    return [part.replace("{case}", str(case_dir)).replace("{actual}", str(actual)) for part in command]


def run(bp: Blueprint, area: Optional[str] = None, case: Optional[str] = None, check_trust: bool = True,
        runner: Callable[..., RunResult] = run_command) -> CheckResult:
    """Run the golden cases (optionally only those of ``area`` / the case ``case``). Items are ``golden:<area>/<case>``."""
    result = CheckResult("golden")
    cases = [item for item in golden_parse.case_dirs(bp.behavior_dir)
             if (area is None or item[0] == area) and (case is None or item[1] == case)]
    command = bp.config.get("goldenCommand")
    reason = None  # type: Optional[str]
    if not command:
        reason = "no goldenCommand configured"
    elif not (any("{case}" in part for part in command) and any("{actual}" in part for part in command)):
        reason = "goldenCommand must contain the placeholders {case} and {actual}"
    elif check_trust and not is_trusted(bp.root, bp.config):
        reason = "project commands are not trusted (run: sdd-amber trust)"
    for case_area, name, folder in cases:
        item_id = "golden:%s/%s" % (case_area, name)
        problems = golden_parse.check_case(folder)
        if problems:
            result.add(item_id, FAIL, "; ".join(problems))
            continue
        data = json.loads(read_text_lf(folder / "case.json"))
        expected_name = data.get("expected")
        if not expected_name:
            result.add(item_id, UNVERIFIED, "the case names no expected file")
            continue
        if reason:
            result.add(item_id, UNVERIFIED, reason)
            continue
        workdir = Path(tempfile.mkdtemp(prefix="sdd-amber-golden-"))
        try:
            actual = workdir / "actual"
            outcome = runner(substitute(command, folder, actual), cwd=str(bp.root), timeout=TIMEOUT)
            if outcome.error and outcome.exit_code is None and not outcome.timed_out:
                result.add(item_id, UNVERIFIED, "adapter could not run: %s" % outcome.error)
            elif outcome.timed_out:
                result.add(item_id, FAIL, "adapter timed out")
            elif outcome.exit_code != 0:
                tail = (outcome.stderr or outcome.stdout).strip().replace("\n", " ")[:200]
                result.add(item_id, FAIL, "adapter exited with %s%s" % (outcome.exit_code, ": " + tail if tail else ""))
            elif not actual.is_file():
                result.add(item_id, FAIL, "adapter wrote no output to the {actual} file")
            else:
                difference = compare(str(data.get("compare") or "bytes"), (folder / expected_name).read_bytes(),
                                     actual.read_bytes())
                if difference:
                    result.add(item_id, FAIL, difference)
                else:
                    result.add(item_id, PASS, "")
        finally:
            shutil.rmtree(str(workdir), ignore_errors=True)
    result.extra["cases"] = len(cases)
    return result
