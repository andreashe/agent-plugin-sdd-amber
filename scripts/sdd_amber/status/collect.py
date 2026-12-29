"""Collect everything ``status`` shows. Read-only; the only side effects are optional test runs."""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from sdd_amber import plugin_version
from sdd_amber.audit import status as audit_status
from sdd_amber.audit import coverage
from sdd_amber.blueprint import config as cfg, validate as validate_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.platform import globbing, procs
from sdd_amber.platform.testresults import PASS, TestRun, run_tests, scan_tags

MAX_LISTED = 50


def _run_states(bp: Blueprint) -> List[Dict[str, Any]]:
    """Runs in progress or finished (seeds of ``rebuild import`` are not runs); see :mod:`sdd_amber.runs.live`."""
    from sdd_amber.runs import live
    return live.run_summaries(bp.root)


def _assumptions(bp: Blueprint) -> int:
    from sdd_amber.runs import live
    return live.assumption_count(bp.root)


def _rebuild_prepared(bp: Blueprint) -> bool:
    """``rebuild import`` left ``rebuild.md`` and a seed, and the first ``rebuild next`` has not come yet."""
    from sdd_amber.runs import state as run_state
    if not (bp.amber / "rebuild.md").is_file():
        return False
    seed = run_state.read_raw(bp.root, "rebuild")
    return seed is not None and "state" not in seed


def _last_runs(bp: Blueprint) -> Dict[str, Dict[str, str]]:
    result = {}  # type: Dict[str, Dict[str, str]]
    folder = bp.amber / ".state" / "last-run"
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict) and isinstance(data.get("endedAt"), str) and data.get("result") in (
                    "ok", "partial", "blocked", "stopped"):
                result[path.stem] = {"at": data["endedAt"], "result": data["result"],
                                     "details": "file:.amber/.state/last-run/%s.json" % path.stem}
    return result


def _effective_status(bp: Blueprint, rule_id: str, entries: Dict[str, Any], decision_map: Dict[str, Any],
                      depth: int = 0) -> str:
    """One status for a rule (a replaced rule counts through its replacement, see ``audit.status``)."""
    statuses = audit_status.effective_statuses(entries, decision_map, rule_id)
    if statuses == ["removed"]:
        return "removed"
    return "planned" if "planned" in statuses else ("shortcut" if "shortcut" in statuses else "implemented")


def feature_summary(bp: Blueprint) -> Dict[str, Any]:
    """Features by computed status from the audit events (section 3.14.1)."""
    entries = bp.entry_map()
    decision_map = bp.decision_map()
    features = []
    counts = {"done": 0, "partial": 0, "planned": 0, "dropped": 0}
    for view in audit_status.feature_views(bp):
        status = audit_status.feature_status_of(bp, view, entries, decision_map)
        key = "done" if status.startswith("done") else status
        counts[key] += 1
        features.append({"event": view.event.effective_id, "title": view.event.title, "status": status})
    return {"counts": counts, "features": features,
            "open": [f for f in features if not f["status"].startswith("done") and f["status"] != "dropped"]}


def rules_without_origin(bp: Blueprint) -> List[str]:
    return audit_status.rules_without_origin(bp)


def area_of_path(config: Dict[str, Any], areas: List[str], rel: str) -> Optional[str]:
    """Which area owns a source file: ``areaPaths`` globs first, else a path segment equal to the area ID."""
    area_paths = config.get("areaPaths") if isinstance(config.get("areaPaths"), dict) else {}
    for area, patterns in area_paths.items():
        if isinstance(patterns, list) and globbing.match_any([str(p) for p in patterns], rel):
            return area
    segments = rel.split("/")
    stems = segments[:-1] + [os.path.splitext(segments[-1])[0]]
    for area in areas:
        if area not in area_paths and area in stems:
            return area
    return None


def changed_files_without_area(bp: Blueprint) -> Optional[List[str]]:
    """Changed files (read-only ``git status``) that belong to no area; ``None`` when not applicable."""
    area_paths = bp.config.get("areaPaths")
    if not isinstance(area_paths, dict) or not area_paths:
        return None
    root = os.path.abspath(str(bp.root))
    top = root
    while not os.path.exists(os.path.join(top, ".git")):    # git prints paths relative to the repository
        if os.path.dirname(top) == top:
            return None
        top = os.path.dirname(top)
    listing = procs.run_command(["git", "status", "--porcelain", "-uall"], cwd=str(bp.root), timeout=60)
    if not listing.ok:
        return None
    base = "" if top == root else os.path.relpath(root, top).replace("\\", "/") + "/"
    test_paths = [str(p) for p in bp.config.get("testPaths", []) if isinstance(p, str)]
    result = []
    for line in listing.stdout.split("\n"):
        if len(line) < 4:
            continue
        path = line[3:].strip().strip('"')
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        if base:
            if not path.startswith(base):
                continue
            path = path[len(base):]
        if path.startswith(".amber/") or globbing.match_any(test_paths, path):
            continue
        if area_of_path(bp.config, bp.area_folders, path) is None:
            result.append(path)
    return sorted(result)


def collect(bp: Blueprint, run_test_command: bool = False, area: Optional[str] = None,
            with_git: bool = True) -> Dict[str, Any]:
    """Everything `status` shows, as one dict (see :mod:`sdd_amber.status.render` and :mod:`.document`).

    ``with_git=False`` skips the read-only ``git status`` behind ``changedWithoutArea`` (hooks: ``status.json`` does not
    contain it)."""
    config = bp.config
    issues = validate_mod.validate(bp)
    errors, warnings = validate_mod.errors_of(issues), validate_mod.warnings_of(issues)
    format_state = cfg.format_check(config) if not bp.config_error else "needs-migrate"
    commands_configured = cfg.has_commands(config)
    report = config.get("testReport")
    mode = "precise" if isinstance(report, dict) and report.get("path") else "coarse"
    test_paths = [str(p) for p in config.get("testPaths", []) if isinstance(p, str)]
    try:
        tags = scan_tags(bp.root, test_paths, config.get("testRuleTagPattern"))
    except ValueError:
        tags = {}
    entries = bp.entry_map()
    decision_map = bp.decision_map()
    areas = []  # type: List[Dict[str, Any]]
    for spec_id, item in bp.specs.items():
        covering = {}  # type: Dict[str, List[str]]
        for r in item.rationale:
            for rule_id in r.rules:
                covering.setdefault(rule_id, []).append(r.basis)
        counts = {"planned": 0, "implemented": 0, "shortcut": 0, "removed": 0}
        review = 0
        without_test = []  # type: List[str]
        without_rationale = []  # type: List[str]
        not_stated = []  # type: List[str]
        superseded = []  # type: List[str]
        for entry in item.entries:
            if entry.status in counts:
                counts[entry.status] += 1
            if entry.status == "removed":
                continue
            if entry.verify == "review":
                review += 1
            elif entry.id not in tags:
                without_test.append(entry.id)
            if entry.id not in covering:
                without_rationale.append(entry.id)
            elif all(basis == "not stated" for basis in covering[entry.id]):
                not_stated.append(entry.id)
            if not entry.fixed:
                for decision_id in entry.decisions:
                    found = decision_map.get(decision_id)
                    if found is not None and found.superseded_by:
                        superseded.append("%s -> %s" % (entry.id, decision_id))
        areas.append({"id": spec_id, "kind": item.kind, "rules": counts, "reviewOnly": review,
                      "withoutTest": without_test, "withoutRationale": without_rationale, "notStated": not_stated,
                      "supersededReferences": superseded, "lines": item.line_count})
    unknown_tags = sorted((rule, places[0][0], places[0][1]) for rule, places in tags.items() if rule not in entries)
    tests = {"mode": mode, "testsScanned": bool(test_paths), "ran": False, "failing": [], "unverified": None,
             "recommendReport": mode == "coarse"}  # type: Dict[str, Any]
    if run_test_command:
        run = run_tests(bp.root, config)  # type: TestRun
        tests["ran"] = run.executed
        tests["unverified"] = run.unverified
        if run.executed:
            if mode == "coarse":
                if run.exit_code != 0:
                    tests["failing"] = ["(all tagged rules: the test command failed; coarse mode has no per-rule result)"]
            else:
                tests["failing"] = sorted(
                    entry.id for entry in entries.values()
                    if entry.status in ("implemented", "shortcut") and entry.verify == "test" and
                    run.outcome(entry.id).state != PASS)
            tests["message"] = run.message
    features = feature_summary(bp)
    origin = rules_without_origin(bp)
    inbox = bp.inbox_summary()
    runs = _run_states(bp)
    data = {
        "pluginVersion": plugin_version(), "root": str(bp.root), "formatVersion": cfg.format_version(config),
        "formatCheck": format_state, "projectVersion": config.get("projectVersion", "0.0.0"),
        "valid": not errors, "errors": errors, "warnings": warnings, "commandsConfigured": commands_configured,
        "trusted": True, "tests": tests, "areas": areas, "unknownTags": unknown_tags, "features": features,
        "architectureDecisions": len([e for e in bp.events if e.kind == "architecture"]),
        "rulesWithoutOrigin": origin, "inbox": inbox, "runs": runs, "lastRuns": _last_runs(bp),
        "rebuildPrepared": _rebuild_prepared(bp),
        "changedWithoutArea": changed_files_without_area(bp) if with_git else None,
        "assumptions": _assumptions(bp), "coverage": coverage.build(bp),
    }
    from sdd_amber.status.nextaction import next_action
    data["nextAction"] = next_action(data)
    return data
