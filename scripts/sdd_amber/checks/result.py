"""The result of a check (section 8.3): pass (exit 0), fail (exit 1) or unverified (exit 3)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sdd_amber.machine import jsonio

PASS, FAIL, UNVERIFIED = "pass", "fail", "unverified"
EXIT_CODES = {PASS: 0, FAIL: 1, UNVERIFIED: 3}


class CheckResult:
    """Outcome of one check command or library call.

    ``items`` are ``{"id", "state", "detail"}`` with ``state`` pass, fail or unverified (the fingerprint check uses
    ok, changed, deleted and added as ``detail`` kinds, see :mod:`sdd_amber.checks.fingerprint`).
    A check fails when any item fails, is unverified when nothing failed but an item or the whole check could
    not be performed, and passes otherwise.
    """

    def __init__(self, command: str) -> None:
        self.command = command
        self.items = []  # type: List[Dict[str, Any]]
        self.warnings = []  # type: List[str]
        self.reason = None  # type: Optional[str]    # set when the whole check could not be performed
        self.extra = {}  # type: Dict[str, Any]

    def add(self, item_id: str, state: str, detail: str = "", **more: Any) -> None:
        item = {"id": item_id, "state": state, "detail": detail}  # type: Dict[str, Any]
        item.update(more)
        self.items.append(item)

    def unverified_all(self, reason: str) -> "CheckResult":
        self.reason = reason
        return self

    @property
    def result(self) -> str:
        if any(item["state"] == FAIL for item in self.items):
            return FAIL
        if self.reason is not None or any(item["state"] == UNVERIFIED for item in self.items):
            return UNVERIFIED
        return PASS

    @property
    def exit_code(self) -> int:
        return EXIT_CODES[self.result]

    def counts(self) -> Dict[str, int]:
        counts = {PASS: 0, FAIL: 0, UNVERIFIED: 0}
        for item in self.items:
            counts[item["state"]] = counts.get(item["state"], 0) + 1
        return counts

    def document(self) -> Dict[str, Any]:
        body = {"command": self.command, "result": self.result, "reason": self.reason, "counts": self.counts(),
                "items": self.items, "warnings": self.warnings}  # type: Dict[str, Any]
        body.update(self.extra)
        return jsonio.document("check-result", body)

    def text(self, limit: int = 40) -> str:
        counts = self.counts()
        lines = ["%s: %s (%d pass, %d fail, %d unverified)" % (
            self.command, self.result, counts[PASS], counts[FAIL], counts[UNVERIFIED])]
        if self.reason:
            lines.append("  unverified: " + self.reason)
        shown = [i for i in self.items if i["state"] != PASS] or []
        for item in shown[:limit]:
            lines.append("  %s %s%s" % (item["state"].upper(), item["id"], (": " + item["detail"]) if item["detail"] else ""))
        if len(shown) > limit:
            lines.append("  ... and %d more (use --json)" % (len(shown) - limit))
        for warning in self.warnings[:limit]:
            lines.append("  warning: " + warning)
        return "\n".join(lines)
