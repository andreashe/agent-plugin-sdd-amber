"""Read JUnit XML reports (section 8.2)."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Optional, Union

PASSED, FAILED, ERROR, SKIPPED = "passed", "failed", "error", "skipped"


class TestCaseResult:
    """One ``<testcase>``; ``status`` is passed, failed, error or skipped."""
    __test__ = False  # not a unittest/pytest test class

    def __init__(self, name: str, classname: str, status: str) -> None:
        self.name = name
        self.classname = classname
        self.status = status

    @property
    def passed(self) -> bool:
        return self.status == PASSED

    @property
    def full_name(self) -> str:
        return (self.classname + " " + self.name).strip()


class JUnitError(Exception):
    """The report cannot be read."""


def parse_junit(path: Union[str, Path]) -> List[TestCaseResult]:
    """Parse a JUnit XML file (``<testsuites>`` or a single ``<testsuite>``)."""
    try:
        tree = ET.parse(str(path))
    except (ET.ParseError, OSError) as exc:
        raise JUnitError(str(exc))
    results = []  # type: List[TestCaseResult]
    for case in tree.getroot().iter("testcase"):
        names = {child.tag for child in case}
        if "error" in names:
            status = ERROR
        elif "failure" in names:
            status = FAILED
        elif "skipped" in names:
            status = SKIPPED
        else:
            status = PASSED
        results.append(TestCaseResult(case.get("name", ""), case.get("classname", ""), status))
    return results
