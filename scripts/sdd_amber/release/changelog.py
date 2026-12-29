"""``changelog``: what changed since the last release, from the blueprint only (section 5.7).

``collect`` gathers the unreleased rules and decisions, the proposed version bump and the feature grouping. Writing
``CHANGELOG.md`` is the skill's job; ``apply_version`` stamps the version into rules, decisions and ``amber.json``.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sdd_amber.audit import coverage, evidence, index as audit_index
from sdd_amber.blueprint import config as cfg, golden, index as index_mod, spec as spec_mod, validate as validate_mod
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.platform.fsio import atomic_write_text, read_text

SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
CONTRACT_AREAS = ("api", "integrations")
FIRST_RELEASE = "0.1.0"


class ChangelogError(Exception):
    def __init__(self, code: str, message: str, ref: Optional[str] = None) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.ref = ref


def parse_version(text: str) -> Optional[Tuple[int, int, int]]:
    match = SEMVER.match(text or "")
    return (int(match.group(1)), int(match.group(2)), int(match.group(3))) if match else None


def bump(version: str, kind: str) -> str:
    major, minor, patch = parse_version(version) or (0, 0, 0)
    if kind == "major":
        return "%d.0.0" % (major + 1)
    if kind == "minor":
        return "%d.%d.0" % (major, minor + 1)
    return "%d.%d.%d" % (major, minor, patch + 1)


def _rule_view(bp: Blueprint, entry: spec_mod.Entry, features: Dict[str, Dict[str, str]]) -> Dict[str, Any]:
    feature = features.get(entry.id)
    return {"id": entry.id, "area": entry.spec_id, "kind": "fixed" if entry.fixed else "rule", "text": entry.text,
            "status": entry.status, "since": entry.since, "verify": entry.verify, "decisions": entry.decisions,
            "feature": feature["event"] if feature else None, "featureTitle": feature["title"] if feature else None,
            "path": bp.rel(bp.specs[entry.spec_id].path), "line": entry.line}


def _feature_map(bp: Blueprint) -> Dict[str, Dict[str, str]]:
    """Rule ID -> the first feature event that lists it (from the audit index)."""
    mapping = {}  # type: Dict[str, Dict[str, str]]
    for feature in audit_index.build_index(bp)["features"]:
        for rule in feature["rules"]:
            mapping.setdefault(rule["id"], {"event": feature["event"], "title": feature["title"]})
    return mapping


def collect(bp: Blueprint) -> Dict[str, Any]:
    """The ``changelog`` document body."""
    issues = validate_mod.errors_of(validate_mod.validate(bp))
    current = str(bp.config.get("projectVersion") or "0.0.0")
    decisions = bp.decision_map()
    features = _feature_map(bp)
    added, removed, planned, never_shipped = [], [], 0, []  # type: List[Any], List[Any], int, List[str]
    for entry in bp.all_entries():
        if entry.status == "planned":
            planned += 1
        elif entry.status == "removed":
            removing = [d for d in entry.decisions if d in decisions and decisions[d].version == "unreleased"
                        and decisions[d].status != "rejected"]
            if not removing:
                continue
            if entry.since == "unreleased":
                never_shipped.append(entry.id)       # removed before it was ever released: no changelog entry
                continue
            view = _rule_view(bp, entry, features)
            view["removedBy"] = removing
            removed.append(view)
        elif entry.since == "unreleased":
            added.append(_rule_view(bp, entry, features))
    changes = []
    for item in sorted(bp.decisions, key=lambda d: d.effective_id):
        if item.version != "unreleased":
            continue
        changes.append({"id": item.effective_id, "title": item.title, "status": item.status, "area": item.owner,
                        "origin": item.origin, "rules": item.rules, "supersedes": item.supersedes,
                        "decision": " ".join(item.sections.get("Decision", "").split())[:600],
                        "path": bp.rel(item.path)})
    breaking = [{"rule": r["id"], "area": r["area"], "reason": "a released %s of %s was removed or replaced" % (
        "fixed requirement" if r["kind"] == "fixed" else "rule", r["area"])} for r in removed
        if r["area"] in CONTRACT_AREAS]
    contract_files = sorted(bp.rel(p) for p in (bp.behavior_dir / "api").glob("openapi.*")) \
        if (bp.behavior_dir / "api").is_dir() else []
    cases = [bp.rel(folder / "case.json") for _a, _n, folder in golden.case_dirs(bp.behavior_dir)]
    first = current == "0.0.0"
    parsed = parse_version(current) or (0, 0, 0)
    reasons = []  # type: List[str]
    if breaking:
        kind = "major"
        reasons.append("%d released rule(s) of api or integrations were removed or replaced" % len(breaking))
    elif added:
        kind = "minor"
        reasons.append("%d rule(s) became implemented" % len(added))
    elif removed or changes:
        kind = "patch"
        reasons.append("only decisions or removals are unreleased")
    else:
        kind = "patch"
        reasons.append("nothing in the blueprint is unreleased: ask what was fixed")
    proposed = bump(current, kind)
    if kind == "major" and parsed[0] == 0:
        proposed, kind = bump(current, "minor"), "minor"
        reasons.append("the version is below 1.0.0, so breaking changes raise the minor version")
    if first:
        proposed, kind = FIRST_RELEASE, "minor"
        reasons.append("first release")
    groups = {}  # type: Dict[str, Dict[str, Any]]
    for view in added + removed:
        if view["feature"]:
            group = groups.setdefault(view["feature"], {"event": view["feature"], "title": view["featureTitle"],
                                                        "added": [], "removed": []})
            group["added" if view in added else "removed"].append(view["id"])
    proof = coverage.build(bp)
    gaps = coverage.open_requirements(proof)
    stopped = bool(gaps) and coverage.required_for_release(bp.config)
    reason = None  # type: Optional[str]
    if issues:
        reason = "the blueprint has %d validation error(s); release stops" % len(issues)
    elif stopped:
        reason = "%d requirement(s) of features in this release are not proven: %s" % (
            len(gaps), "; ".join(coverage.gap_line(gap) for gap in gaps[:5]))
    return {"projectVersion": current, "firstRelease": first,
            "proposed": {"bump": kind, "version": proposed, "reasons": reasons},
            "added": added, "removed": removed, "decisions": changes, "features": list(groups.values()),
            "ungrouped": [v["id"] for v in added + removed if not v["feature"]],
            "breaking": breaking, "contractFiles": contract_files + cases, "plannedRules": planned,
            "removedBeforeRelease": never_shipped, "validationErrors": len(issues),
            "coverage": dict(proof["summary"], required=coverage.required_for_release(bp.config),
                             openRequirements=[{"id": gap["id"], "event": gap["event"], "gaps": gap["gaps"]} for gap in gaps]),
            "blocked": bool(issues) or stopped, "blockedReason": reason}


def _accept_gaps(bp: Blueprint, version: str, accepted: List[str]) -> List[str]:
    """Refuse open requirements that the user did not accept (release-18, release-19); record the accepted ones."""
    if not coverage.required_for_release(bp.config) and not accepted:
        return []
    gaps = {gap["id"]: gap for gap in coverage.open_requirements(coverage.build(bp))}
    unknown = [name for name in accepted if name not in gaps]
    if unknown:
        raise ChangelogError("not-open", "not an open requirement of this release: %s" % ", ".join(unknown))
    left = [name for name in gaps if name not in accepted]
    if left and coverage.required_for_release(bp.config):
        raise ChangelogError("not-covered", "%d requirement(s) are not proven; finish them or accept them with "
                             "--accept-open:\n%s" % (len(left), "\n".join("- " + coverage.gap_line(gaps[n]) for n in left)),
                             "req:" + left[0])
    if not accepted:
        return []
    data = evidence.load(bp.root)
    data["accepted"].update({name: version for name in accepted})
    return [evidence.save(bp.root, data)]


def apply_version(bp: Blueprint, version: str, accepted: Sequence[str] = ()) -> List[str]:
    """Stamp ``version`` into the ``Since`` column of every unreleased rule row and the ``Version`` line of every
    unreleased decision; regenerate the indexes; set ``projectVersion``. Returns the changed paths."""
    if not SEMVER.match(version):
        raise ChangelogError("invalid-version", "the version must look like 1.2.3 (found %r)" % version)
    if validate_mod.errors_of(validate_mod.validate(bp)):
        raise ChangelogError("validation-errors", "the blueprint has validation errors; release stops "
                             "(run sdd-amber validate)")
    current = str(bp.config.get("projectVersion") or "0.0.0")
    if (parse_version(version) or (0, 0, 0)) <= (parse_version(current) or (0, 0, 0)):
        raise ChangelogError("version-not-greater", "version %s is not greater than the current version %s" % (
            version, current))
    changed = _accept_gaps(bp, version, list(accepted))
    for item in bp.specs.values():
        edits = {entry.line: {3: version} for entry in item.entries if entry.since == "unreleased"}
        if edits:
            spec_mod.rewrite_rows(item.path, edits)
            changed.append(bp.rel(item.path))
    for decision in bp.decisions:
        if decision.version != "unreleased":
            continue
        text, newline = read_text(decision.path)
        lines = text.split("\n")
        number = decision.line_of.get("Version")
        if not number or not lines[number - 1].startswith("- Version:"):
            continue
        lines[number - 1] = "- Version: " + version
        atomic_write_text(decision.path, "\n".join(lines), newline)
        changed.append(bp.rel(decision.path))
    config = dict(bp.config)
    config["projectVersion"] = version
    cfg.write_config(bp.root, config)
    changed.append(".amber/amber.json")
    changed += index_mod.regenerate(Blueprint(bp.root))
    return sorted(set(changed))
