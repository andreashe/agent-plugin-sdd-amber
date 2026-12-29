"""Plain-text rendering of ``status`` (design-1: readable without colors at any width)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sdd_amber.audit import coverage


def _row(cells: List[str], widths: List[int]) -> str:
    return "  ".join(cell.ljust(width) for cell, width in zip(cells, widths)).rstrip()


def render(data: Dict[str, Any], area: Optional[str] = None) -> str:
    out = []  # type: List[str]
    out.append("sdd-amber status: %s" % data["root"])
    out.append("Format %s (%s), project version %s, plugin %s" % (
        data["formatVersion"], data["formatCheck"], data["projectVersion"], data["pluginVersion"]))
    out.append("Validation: %s (%d errors, %d warnings)" % ("ok" if data["valid"] else "FAILED", len(data["errors"]),
                                                          len(data["warnings"])))
    out.append("Project commands: %s" % ("configured" if data["commandsConfigured"] else "none configured"))
    tests = data["tests"]
    if tests["mode"] == "precise":
        out.append("Test results: precise mode (JUnit report)")
    else:
        out.append("Test results: coarse mode (exit code only); configure testReport in amber.json for per-rule results")
    action = data["nextAction"]
    out.append("Next action: %s%s" % (action["what"], " - " + action["hint"] if action.get("hint") else ""))
    out.append("")
    shown = [a for a in data["areas"] if area is None or a["id"] == area]
    header = ["Area", "planned", "impl", "short", "removed", "review", "no test", "no why", "not stated"]
    rows = [header]
    for item in shown:
        rows.append([item["id"], str(item["rules"]["planned"]), str(item["rules"]["implemented"]),
                     str(item["rules"]["shortcut"]), str(item["rules"]["removed"]), str(item["reviewOnly"]),
                     str(len(item["withoutTest"])), str(len(item["withoutRationale"])), str(len(item["notStated"]))])
    widths = [max(len(r[i]) for r in rows) for i in range(len(header))]
    for row in rows:
        out.append(_row(row, widths))
    counts = data["features"]["counts"]
    out.append("")
    out.append("Features: done %d, partial %d, planned %d, dropped %d" % (
        counts["done"], counts["partial"], counts["planned"], counts["dropped"]))
    for feature in data["features"]["open"]:
        out.append("  %s %s [%s]" % (feature["event"], feature["title"], feature["status"]))
    proof = data["coverage"]
    out.append("Next release: %d requirement(s) proven, %d open, %d accepted" % (
        proof["summary"]["proven"], proof["summary"]["open"], proof["summary"]["accepted"]))
    gaps = coverage.open_requirements(proof)
    out += ["  " + coverage.gap_line(gap) for gap in gaps[:10]]
    if len(gaps) > 10:
        out.append("  ... %d more, see sdd-amber audit coverage" % (len(gaps) - 10))
    out.append("Architecture decisions: %d; rules without origin: %d" % (
        data["architectureDecisions"], len(data["rulesWithoutOrigin"])))
    inbox = data["inbox"]
    out.append("Inbox: %s (%d unanswered, %d answered, %d invalid, %d items%s)" % (
        inbox["state"], inbox["questionsUnanswered"], inbox["questionsAnswered"], inbox["questionsInvalid"],
        inbox["itemsUnprocessed"], ", requests.md pending" if inbox["requestsPending"] else ""))
    for run in data["runs"]:
        out.append("Run: %s %s%s%s (%d/%d)" % (run["kind"], run["state"], ", step " + run["step"] if run["step"] else "",
                                              ", " + run["area"] if run["area"] else "",
                                              run["progress"]["done"], run["progress"]["total"]))
    problems = []  # type: List[str]
    for issue in data["errors"][:20]:
        problems.append("error %s: %s%s" % (issue.code, issue.message, " (%s)" % issue.path if issue.path else ""))
    if len(data["errors"]) > 20:
        problems.append("... %d more errors" % (len(data["errors"]) - 20))
    if tests["failing"]:
        problems.append("rules with failing tests: " + ", ".join(tests["failing"][:20]))
    if tests["ran"] is False and tests.get("unverified"):
        problems.append("tests not run: " + tests["unverified"])
    for rule, path, line in data["unknownTags"][:20]:
        problems.append("test references unknown rule %s (%s:%d)" % (rule, path, line))
    for item in shown:
        if item["supersededReferences"]:
            problems.append("%s: rules reference superseded decisions: %s" % (
                item["id"], ", ".join(item["supersededReferences"][:10])))
        if item["lines"] > 300:
            problems.append("%s: spec.md has %d lines (more than 300)" % (item["id"], item["lines"]))
    if data["changedWithoutArea"]:
        problems.append("changed files without an area: " + ", ".join(data["changedWithoutArea"][:10]) + (
            " ..." if len(data["changedWithoutArea"]) > 10 else ""))
    out.append("")
    out.append("Problems:" if problems else "No problems found.")
    out += ["  - " + line for line in problems]
    if area is not None:
        out.append("")
        for item in shown:
            out.append("Details for %s:" % item["id"])
            out.append("  rules without a tagged test: " + (", ".join(item["withoutTest"]) or "none"))
            out.append("  rules without a rationale entry: " + (", ".join(item["withoutRationale"]) or "none"))
            out.append("  rules whose reason is not stated: " + (", ".join(item["notStated"]) or "none"))
    return "\n".join(out) + "\n"
