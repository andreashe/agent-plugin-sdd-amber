"""``status.json`` (the project overview document, ``status`` schema) built from :func:`collect`."""
from __future__ import annotations

from typing import Any, Dict

from sdd_amber.audit import coverage
from sdd_amber.machine import jsonio


def build_document(data: Dict[str, Any]) -> Dict[str, Any]:
    totals = {"planned": 0, "implemented": 0, "shortcut": 0, "removed": 0}
    without_test = without_rationale = 0
    for area in data["areas"]:
        for key in totals:
            totals[key] += area["rules"][key]
        without_test += len(area["withoutTest"])
        without_rationale += len(area["withoutRationale"])
    inbox = data["inbox"]
    counts = data["features"]["counts"]
    return jsonio.document("status", {
        "pluginVersion": data["pluginVersion"],
        "generatedAt": jsonio.now_iso(),
        "blueprint": {"root": data["root"], "formatVersion": data["formatVersion"] or 0,
                      "projectVersion": data["projectVersion"], "valid": data["valid"], "trusted": data["trusted"]},
        "nextAction": data["nextAction"],
        "inbox": {"state": inbox["state"], "questionsUnanswered": inbox["questionsUnanswered"],
                  "details": "file:.amber/inbox/status.json"},
        "rules": dict(totals, withoutTest=without_test, withoutRationale=without_rationale),
        "features": {"done": counts["done"], "partial": counts["partial"], "planned": counts["planned"],
                     "dropped": counts["dropped"], "details": "file:.amber/audit/index.json"},
        "coverage": dict(data["coverage"]["summary"],
                         openRequirements=[row["id"] for row in coverage.open_requirements(data["coverage"])]),
        "runs": data["runs"],
        "lastRuns": data["lastRuns"],
    })


def build_detailed(data: Dict[str, Any]) -> Dict[str, Any]:
    """``status --json``: the overview plus details (fields are only added to the overview schema)."""
    document = build_document(data)
    document["details"] = {
        "formatCheck": data["formatCheck"], "tests": data["tests"],
        "areas": data["areas"], "unknownTags": [{"rule": r, "path": p, "line": n} for r, p, n in data["unknownTags"]],
        "features": data["features"]["features"], "architectureDecisions": data["architectureDecisions"],
        "rulesWithoutOrigin": len(data["rulesWithoutOrigin"]), "inbox": data["inbox"],
        "errors": [issue.to_json() for issue in data["errors"]],
        "warnings": [issue.to_json() for issue in data["warnings"]],
        "changedWithoutArea": data["changedWithoutArea"], "assumptions": data["assumptions"],
    }
    return document
