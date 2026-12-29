"""``sdd-amber validate``: every error and warning of section 8.1.

Each check is a function ``check_*(bp, out)`` that appends :class:`Issue` objects to ``out``.
Checks that belong to later blocks are separate functions marked ``EXTENSION (B05..B07)``; further checks
can be added with :func:`register_check` without touching this module.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from sdd_amber import SUPPORTED_FORMAT_VERSION
from sdd_amber.blueprint.ignore import BASE_ENTRIES, ENTRIES
from sdd_amber.blueprint import audit, comparisons, config as cfg, decisions, golden, index as index_mod
from sdd_amber.blueprint import inbox, rulebook, spec
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.platform.fsio import read_text_lf

ERROR, WARNING = "error", "warning"
_EXTRA_CHECKS = []  # type: List[Callable[[Blueprint, List["Issue"]], None]]


class Issue:
    """One validation finding."""

    def __init__(self, severity: str, code: str, message: str, path: Optional[str] = None,
                 line: Optional[int] = None, refs: Optional[List[str]] = None) -> None:
        self.severity = severity
        self.code = code
        self.message = message
        self.path = path
        self.line = line
        self.refs = refs or []

    def to_json(self) -> Dict[str, Any]:
        result = {"severity": self.severity, "code": self.code, "message": self.message,
                  "path": self.path, "line": self.line}  # type: Dict[str, Any]
        if self.refs:
            result["refs"] = self.refs
        return result

    def __repr__(self) -> str:
        return "Issue(%s, %s, %s)" % (self.severity, self.code, self.message)


def register_check(function: Callable[[Blueprint, List[Issue]], None]) -> None:
    """Add a check that runs after the built-in ones (used by later blocks)."""
    _EXTRA_CHECKS.append(function)


def _err(out: List[Issue], code: str, message: str, path: Optional[str] = None, line: Optional[int] = None,
         refs: Optional[List[str]] = None) -> None:
    out.append(Issue(ERROR, code, message, path, line, refs))


def _warn(out: List[Issue], code: str, message: str, path: Optional[str] = None, line: Optional[int] = None,
          refs: Optional[List[str]] = None) -> None:
    out.append(Issue(WARNING, code, message, path, line, refs))


# --- amber.json -------------------------------------------------------------------------------------------

def check_config(bp: Blueprint, out: List[Issue]) -> bool:
    """Returns False when the rest cannot be checked (missing, broken or too-new ``amber.json``)."""
    path = ".amber/amber.json"
    if bp.config_error:
        _err(out, bp.config_error[0], bp.config_error[1], path)
        return False
    version = cfg.format_version(bp.config)
    if version is not None and version > SUPPORTED_FORMAT_VERSION:
        _err(out, "format-too-new", "blueprint format version %d is newer than the supported version %d: update the "
             "plugin" % (version, SUPPORTED_FORMAT_VERSION), path)
        return False
    for code, message in cfg.config_issues(bp.config):
        _err(out, code, message, path)
    if version is not None and version < SUPPORTED_FORMAT_VERSION:
        _warn(out, "format-outdated", "blueprint format version %d is older than %d: run /sdd-amber:migrate" % (
            version, SUPPORTED_FORMAT_VERSION), path)
    return True


# --- structure: areas, layers, overview ------------------------------------------------------------------

def check_structure(bp: Blueprint, out: List[Issue]) -> None:
    areas, layers = bp.area_folders, bp.layer_folders
    for name in areas + layers:
        reason = cfg.valid_id(name)
        if reason:
            folder = bp.folder_of(name)
            _err(out, "id-invalid", "folder name %r %s" % (name, reason), bp.rel(folder) if folder else None)
    for name in sorted(set(areas) & set(layers)):
        _err(out, "id-not-unique", "%r is both an area and a layer" % name)
    for name in ("data", "api", "integrations"):
        if name not in areas:
            _err(out, "standard-area-missing", "the standard area %r does not exist" % name, ".amber/behavior")
    for kind, base, names in (("area", bp.behavior_dir, areas), ("layer", bp.layers_dir, layers)):
        for name in names:
            folder = base / name
            if not (folder / "spec.md").is_file():
                _err(out, "spec-missing", "%s %r has no spec.md" % (kind, name), bp.rel(folder))
            if not (folder / "decisions").is_dir():
                _err(out, "decisions-missing", "%s %r has no decisions/ folder" % (kind, name), bp.rel(folder))
    overview = bp.overview
    overview_path = ".amber/behavior/overview.md"
    if not overview.exists:
        _err(out, "overview-missing", "behavior/overview.md is missing", overview_path)
    else:
        for code, message in overview.problems:
            _err(out, code, message, overview_path)
        listed = [row.area for row in overview.rows]
        for name in areas:
            if name not in listed:
                _err(out, "overview-area-missing", "area %r is not listed in overview.md" % name, overview_path)
        for row in overview.rows:
            if row.area not in areas:
                _err(out, "overview-area-unknown", "overview.md lists %r, which has no folder" % row.area,
                     overview_path, row.line)
    configured = bp.layer_ids
    for name in layers:
        if name not in configured:
            _err(out, "layer-unregistered", "layer folder %r is not in amber.json layers" % name, ".amber/amber.json")
    for name in configured:
        if name not in layers:
            _err(out, "layer-folder-missing", "amber.json layer %r has no folder under layers/" % name,
                 ".amber/amber.json")


# --- specs: rules, fixed requirements, rationale ---------------------------------------------------------

def check_specs(bp: Blueprint, out: List[Issue]) -> None:
    decision_map = bp.decision_map()
    seen = {}  # type: Dict[str, str]
    for spec_id, item in bp.specs.items():
        path = bp.rel(item.path)
        for problem in item.problems:
            _err(out, problem.code, problem.message, path, problem.line)
        if item.marker_id is None:
            _warn(out, "spec-marker", "no <!-- amber:%s id=... --> marker" % item.kind, path)
        elif item.marker_id != spec_id or item.marker_kind != item.kind:
            _err(out, "spec-marker", "marker says %s %r but the folder is %s %r" % (
                item.marker_kind, item.marker_id, item.kind, spec_id), path)
        expected = spec.AREA_SECTIONS if item.kind == "area" else spec.LAYER_SECTIONS
        names = item.section_names()
        missing = [name for name in expected if name not in names]
        if missing:
            _warn(out, "spec-structure", "missing sections: " + ", ".join(missing), path)
        elif [n for n in names if n in expected] != expected:
            _warn(out, "spec-structure", "sections must appear in the order: " + ", ".join(expected), path)
        if item.line_count > 300:
            _warn(out, "spec-too-long", "spec.md has %d lines (more than 300)" % item.line_count, path)
        for entry in item.entries:
            _check_entry(bp, out, item, entry, path, seen, decision_map)
        _check_rationale(bp, out, item, path)


def _check_entry(bp: Blueprint, out: List[Issue], item: spec.Spec, entry: spec.Entry, path: str,
                 seen: Dict[str, str], decision_map: Dict[str, decisions.Decision]) -> None:
    kind = "fixed requirement" if entry.fixed else "rule"
    ref = [entry.id]
    prefix = item.folder_id + "-"
    pattern = (r"^F[1-9][0-9]*$" if entry.fixed else r"^[1-9][0-9]*$")
    if not entry.id.startswith(prefix) or not re.match(pattern, entry.id[len(prefix):]):
        _err(out, "rule-id", "%s ID %r must be %s%s<n>%s" % (kind, entry.id, prefix, "F" if entry.fixed else "",
             " (positive integer, no leading zeros)"), path, entry.line, ref)
    if entry.id in seen:
        _err(out, "rule-duplicate-id", "duplicate ID %s (also in %s)" % (entry.id, seen[entry.id]), path,
             entry.line, ref)
    else:
        seen[entry.id] = path
    if entry.status not in spec.STATUSES:
        _err(out, "rule-status", "%s has invalid status %r" % (entry.id, entry.status), path, entry.line, ref)
    if entry.verify not in spec.VERIFY_VALUES:
        _err(out, "rule-verify", "%s has invalid Verify value %r" % (entry.id, entry.verify), path, entry.line, ref)
    if entry.status == "planned" and entry.since != spec.DASH:
        _err(out, "rule-since", "%s is planned but Since is %r (must be \u2014)" % (entry.id, entry.since), path,
             entry.line, ref)
    if entry.status == "removed" and not entry.struck:
        _warn(out, "rule-strike", "%s is removed but its text is not struck through" % entry.id, path, entry.line, ref)
    if entry.fixed:
        return
    for decision_id in entry.decisions:
        if decision_id not in decision_map:
            _err(out, "rule-decision-missing", "%s references decision %s, which does not exist" % (
                entry.id, decision_id), path, entry.line, ref)
    if entry.status == "shortcut":
        if not any(decision_map.get(d) is not None and decision_map[d].status == "shortcut" for d in entry.decisions):
            _err(out, "rule-shortcut-decision", "%s is a shortcut but references no decision with status shortcut" %
                 entry.id, path, entry.line, ref)
    if entry.status == "removed" and not entry.decisions:
        _err(out, "rule-removed-decision", "%s is removed but names no decision" % entry.id, path, entry.line, ref)
    if entry.status != "removed":
        for decision_id in entry.decisions:
            found = decision_map.get(decision_id)
            if found is not None and found.superseded_by:
                _warn(out, "rule-superseded-decision", "%s references %s, which is %s" % (
                    entry.id, decision_id, found.status), path, entry.line, ref)


def _check_rationale(bp: Blueprint, out: List[Issue], item: spec.Spec, path: str) -> None:
    known = bp.entry_map()
    covered = set()
    for entry in item.rationale:
        if entry.basis not in spec.BASIS_VALUES:
            _err(out, "rationale-basis", "Rationale basis must be stated, derived or not stated, found %r" %
                 entry.basis, path, entry.line)
        for rule_id in entry.rules:
            covered.add(rule_id)
            if rule_id not in known:
                _warn(out, "rationale-unknown-rule", "Rationale names unknown rule %s" % rule_id, path, entry.line,
                      [rule_id])
    if item.kind == "area" or item.kind == "layer":
        missing = [e.id for e in item.entries if e.status != "removed" and e.id not in covered]
        if missing:
            _warn(out, "rule-without-rationale", "%d non-removed rules have no Rationale entry (%s%s)" % (
                len(missing), ", ".join(missing[:5]), ", ..." if len(missing) > 5 else ""), path, None, missing)


# --- decisions -----------------------------------------------------------------------------------------

def check_decisions(bp: Blueprint, out: List[Issue]) -> None:
    by_id = {}  # type: Dict[str, List[decisions.Decision]]
    for item in bp.decisions:
        path = bp.rel(item.path)
        for problem in item.problems:
            _err(out, problem.code, problem.message, path, problem.line)
        if item.id and item.file_id and item.id != item.file_id:
            _err(out, "decision-file-name", "heading ID %s does not match the file name ID %s" % (
                item.id, item.file_id), path, 1)
        by_id.setdefault(item.effective_id, []).append(item)
        if item.header:
            if not (item.status in decisions.STATUS_VALUES or item.superseded_by):
                _err(out, "decision-status", "invalid status %r" % item.status, path, item.line_of.get("Status"))
            if item.origin not in decisions.ORIGIN_VALUES:
                _err(out, "decision-origin", "Origin must be user or ai, found %r" % item.origin, path,
                     item.line_of.get("Origin"))
            if not decisions.VERSION_RE.match(item.version):
                _err(out, "decision-version", "invalid Version %r" % item.version, path, item.line_of.get("Version"))
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", item.date):
                _err(out, "decision-date", "invalid Date %r" % item.date, path, item.line_of.get("Date"))
        missing = [name for name in decisions.SECTIONS if name not in item.sections]
        if missing:
            _warn(out, "decision-sections", "missing sections: " + ", ".join(missing), path)
        for name in decisions.SECTIONS:
            if name in item.sections and not item.sections[name]:
                _warn(out, "decision-empty-section", "section '%s' is empty" % name, path)
    for decision_id, items in by_id.items():
        if decision_id and len(items) > 1:
            _err(out, "decision-duplicate-id", "decision ID %s is used by %d records: %s" % (
                decision_id, len(items), ", ".join(bp.rel(i.path) for i in items)), bp.rel(items[0].path),
                None, [decision_id])
    lookup = bp.decision_map()
    for item in bp.decisions:
        path = bp.rel(item.path)
        for target_id in item.supersedes:
            target = lookup.get(target_id)
            if target is None:
                _err(out, "supersede-link", "%s supersedes %s, which does not exist" % (item.effective_id, target_id),
                     path, item.line_of.get("Supersedes"))
            elif target.superseded_by != item.effective_id:
                _err(out, "supersede-link", "%s supersedes %s, but its status is %r (expected 'superseded by %s')" % (
                    item.effective_id, target_id, target.status, item.effective_id), path,
                    item.line_of.get("Supersedes"))
        newer = item.superseded_by
        if newer:
            other = lookup.get(newer)
            if other is None:
                _err(out, "supersede-link", "%s is superseded by %s, which does not exist" % (
                    item.effective_id, newer), path, item.line_of.get("Status"))
            elif item.effective_id not in other.supersedes:
                _err(out, "supersede-link", "%s is superseded by %s, which does not list it under Supersedes" % (
                    item.effective_id, newer), path, item.line_of.get("Status"))
    _check_supersede_cycles(bp, out, lookup)
    known = bp.entry_map()
    for item in bp.decisions:
        unknown = [r for r in item.rules if r not in known]
        if unknown:
            _warn(out, "decision-rule-unknown", "%s names unknown rules: %s" % (item.effective_id, ", ".join(unknown)),
                  bp.rel(item.path), item.line_of.get("Rules"), unknown)


def _check_supersede_cycles(bp: Blueprint, out: List[Issue], lookup: Dict[str, decisions.Decision]) -> None:
    state = {}  # type: Dict[str, int]
    reported = set()

    def visit(node: str, stack: List[str]) -> None:
        state[node] = 0
        stack.append(node)
        for target in lookup[node].supersedes:
            if target not in lookup:
                continue
            if state.get(target) == 0:
                cycle = stack[stack.index(target):]
                key = frozenset(cycle)
                if key not in reported:
                    reported.add(key)
                    _err(out, "supersede-cycle", "supersede cycle: " + " -> ".join(cycle + [target]),
                         bp.rel(lookup[cycle[0]].path), None, cycle)
            elif target not in state:
                visit(target, stack)
        stack.pop()
        state[node] = 1

    for decision_id in lookup:
        if decision_id not in state:
            visit(decision_id, [])


# --- indexes, rulebook, reference blocks, ignore file -------------------------------------------------------

def check_generated_files(bp: Blueprint, out: List[Issue]) -> None:
    """Stale generated files: decision indexes, the README block and (once registered) the audit index."""
    for target, expected in index_mod.compute_outputs(bp).items():
        path = bp.root / target
        rel = target
        if not path.is_file():
            _warn(out, "index-stale", "%s is missing; run sdd-amber index" % rel, rel)
        elif read_text_lf(path) != expected:
            _warn(out, "index-stale", "%s is stale; run sdd-amber index" % rel, rel)


def check_rulebook(bp: Blueprint, out: List[Issue]) -> None:
    path = bp.amber / "README.md"
    rel = ".amber/README.md"
    if not path.is_file():
        _warn(out, "readme-missing", ".amber/README.md is missing (run sdd-amber init-blueprint --repair)", rel)
        return
    text = read_text_lf(path)
    lines = len(text.split("\n")) - (1 if text.endswith("\n") else 0)
    if lines > rulebook.MAX_LINES:
        _warn(out, "readme-too-long", ".amber/README.md has %d lines (more than %d)" % (lines, rulebook.MAX_LINES), rel)
    if rulebook.managed_block(text) is None:
        _warn(out, "readme-markers", "the managed block markers are missing in .amber/README.md", rel)
    if rulebook.generated_block(text) is None:
        _warn(out, "readme-markers", "the generated block markers are missing in .amber/README.md", rel)


def check_project_files(bp: Blueprint, out: List[Issue]) -> None:
    from sdd_amber.init import refblocks
    status = refblocks.reference_status(bp.root)
    for name, state in (("CLAUDE.md", status["claude"]), ("AGENTS.md", status["agents"])):
        if state != "ok":
            _warn(out, "reference-block", "%s has no up-to-date sdd-amber reference block (%s); run /sdd-amber:init" % (
                name, state), name)
    ignore = bp.amber / ".gitignore"
    if not ignore.is_file():
        _warn(out, "gitignore-missing", ".amber/.gitignore is missing", ".amber/.gitignore")
    else:
        lines = [line.strip() for line in read_text_lf(ignore).split("\n")]
        for entry in ENTRIES:
            if entry not in lines and (entry in BASE_ENTRIES or (bp.amber / entry).is_file()):
                _warn(out, "gitignore-entry", ".amber/.gitignore lacks the entry %s" % entry, ".amber/.gitignore")
    if not (bp.inbox_dir / "requests.md").is_file():
        _warn(out, "requests-missing", "inbox/requests.md is missing (run sdd-amber init-blueprint --repair)",
              ".amber/inbox/requests.md")


# --- golden cases ----------------------------------------------------------------------------------------

def check_golden(bp: Blueprint, out: List[Issue]) -> None:
    entries = set(bp.entry_map())
    for area, name, folder in golden.case_dirs(bp.behavior_dir):
        for problem in golden.check_case(folder):
            _err(out, "golden-case", "golden case %s/%s: %s" % (area, name, problem), bp.rel(folder / "case.json"))
        for rule in golden.unknown_rules(folder, entries):
            _warn(out, "golden-rule", "golden case %s/%s names the unknown rule %s" % (area, name, rule),
                  bp.rel(folder / "case.json"))


# --- audit -----------------------------------------------------------------------------------------------

def check_audit(bp: Blueprint, out: List[Issue]) -> None:
    """Event format and references; requirement rows are checked by :func:`check_event_requirements`; the
    freshness of the audit index is part of :func:`check_generated_files`."""
    rules = bp.entry_map()
    decision_map = bp.decision_map()
    events = bp.events
    ids = {}  # type: Dict[str, List[audit.Event]]
    for event in events:
        ids.setdefault(event.effective_id, []).append(event)
    comparison_ids = {c.id for c in bp.comparisons}
    for event in events:
        path = bp.rel(event.path)
        for problem in event.problems:
            _err(out, problem.code, problem.message, path, problem.line)
        for rule_id in event.rules:
            if rule_id not in rules:
                _err(out, "event-unknown-rule", "%s names unknown rule %s" % (event.effective_id, rule_id), path, None,
                     [rule_id])
        for decision_id in event.decisions:
            if decision_id not in decision_map:
                _err(out, "event-unknown-decision", "%s names unknown decision %s" % (event.effective_id, decision_id),
                     path, None, [decision_id])
        if event.comparison and event.comparison not in comparison_ids:
            _err(out, "event-unknown-comparison", "%s names unknown comparison %s" % (
                event.effective_id, event.comparison), path, None, [event.comparison])
        for related in event.relates:
            if related not in ids:
                _err(out, "event-unknown-related", "%s relates to unknown event %s" % (event.effective_id, related),
                     path, None, [related])
        if event.kind == "feature-change" and not event.relates:
            _err(out, "event-relates", "a feature-change event must name the event it relates to", path)
    for event_id, items in ids.items():
        if event_id and len(items) > 1:
            _err(out, "event-duplicate-id", "event ID %s is used by %d files" % (event_id, len(items)),
                 bp.rel(items[0].path), None, [event_id])
    architecture_comparisons = {e.comparison for e in events if e.kind == "architecture" and e.comparison}
    for comparison in bp.comparisons:
        # a comparison counts as recorded once result.md exists; one still in progress has no event yet (D00075)
        if comparison.has_result and comparison.id not in architecture_comparisons:
            _err(out, "comparison-no-event", "comparison %s has no architecture audit event" % comparison.id,
                 bp.rel(comparison.path), None, [comparison.id])
    from sdd_amber.audit import status as audit_status
    mentioned = audit_status.mentioned_rules(bp)
    for area in bp.area_folders:
        item = bp.specs.get(area)
        if item is None:
            continue
        orphans = [e.id for e in item.entries if e.status != "removed" and e.id not in mentioned]
        if orphans:
            _warn(out, "rule-without-origin", "%d non-removed rules in %s are mentioned by no audit event (%s%s)" % (
                len(orphans), area, ", ".join(orphans[:5]), ", ..." if len(orphans) > 5 else ""),
                bp.rel(item.path), None, orphans)


def check_event_requirements(bp: Blueprint, out: List[Issue]) -> None:
    """Requirement rows of feature events: ID of the event, rules that exist, a rule unless out of scope."""
    rules = bp.entry_map()
    for event in bp.events:
        if event.kind not in ("feature", "feature-change"):
            continue
        path = bp.rel(event.path)
        seen = set()
        for item in event.reqs:
            if not item.id.startswith(event.effective_id + ".R") or not item.id[len(event.effective_id) + 2:].isdigit():
                _err(out, "event-requirement-id", "requirement ID %r must be %s.R<n>" % (item.id, event.effective_id),
                     path, item.line)
            if item.id in seen:
                _err(out, "event-requirement-id", "requirement ID %s is used twice" % item.id, path, item.line)
            seen.add(item.id)
            if not item.rules and not item.out_of_scope:
                _err(out, "event-requirement-no-rules", "requirement %s names no rule and is not out of scope" % item.id,
                     path, item.line)
            for rule_id in item.rules:
                if rule_id not in rules:
                    _err(out, "event-unknown-rule", "requirement %s names unknown rule %s" % (item.id, rule_id), path,
                         item.line, [rule_id])


def check_comparisons(bp: Blueprint, out: List[Issue]) -> None:
    """Winner without decision record, decision linking a missing comparison (``result.md`` format: arch/record.py)."""
    decision_map = bp.decision_map()
    for comparison in bp.comparisons:
        if comparison.winner and (comparison.decision is None or comparison.decision not in decision_map):
            _err(out, "comparison-winner-decision", "comparison %s names winner %r but no existing decision record" % (
                comparison.id, comparison.winner), bp.rel(comparison.path / "result.md"), None, [comparison.id])
    existing = {c.id for c in bp.comparisons}
    for item in bp.decisions:
        for found in sorted(set(re.findall(r"comparisons/(A\d{5,})", item.text))):
            if found not in existing:
                _err(out, "decision-comparison-missing", "%s links comparison %s, which does not exist" % (
                    item.effective_id, found), bp.rel(item.path), None, [found])


# --- inbox ----------------------------------------------------------------------------------------------

def check_inbox(bp: Blueprint, out: List[Issue]) -> None:
    base = bp.inbox_dir
    if not base.is_dir():
        return
    for path in sorted(base.iterdir()):
        if not path.is_file() or path.suffix != ".md" or path.name == "requests.md":
            continue
        _, problems, _ = inbox.parse_header(read_text_lf(path))
        for problem in problems:
            _warn(out, "inbox-header", "malformed inbox header: " + problem, bp.rel(path), 1)
    questions_path = base / "questions.md"
    if not questions_path.is_file():
        return
    rel = bp.rel(questions_path)
    questions = inbox.parse_questions(questions_path)
    counter = bp.config.get("counters", {}).get("question", 0) if isinstance(bp.config.get("counters"), dict) else 0
    counter = counter if isinstance(counter, int) else 0
    seen = {}  # type: Dict[str, int]
    for question in questions:
        if question.id != "Q?":
            if question.id in seen:
                _err(out, "question-duplicate-id", "duplicate question ID %s" % question.id, rel, question.line,
                     [question.id])
            seen[question.id] = question.line
            if question.number is not None and question.number > counter:
                _err(out, "question-counter", "%s is higher than counters.question (%d)" % (question.id, counter),
                     rel, question.line, [question.id])
        for code, message in question.problems:
            if code == "question-answer-line":
                _warn(out, code, message, rel, question.line)
            else:
                _err(out, code, message, rel, question.line, [question.id])
        state, _ = inbox.answer_state(question)
        if state == "invalid":
            _warn(out, "answer-invalid", "%s: the answer %r does not match the answer grammar" % (
                question.id, question.answer), rel, question.line, [question.id])


# --- runner ---------------------------------------------------------------------------------------------

def validate(bp: Blueprint) -> List[Issue]:
    """Run every check; returns the issues (errors and warnings) in a stable order."""
    out = []  # type: List[Issue]
    if not check_config(bp, out):
        return out
    check_structure(bp, out)
    check_specs(bp, out)
    check_decisions(bp, out)
    check_golden(bp, out)
    check_audit(bp, out)
    check_event_requirements(bp, out)
    check_comparisons(bp, out)
    check_inbox(bp, out)
    check_generated_files(bp, out)
    check_rulebook(bp, out)
    check_project_files(bp, out)
    for extra in _EXTRA_CHECKS:
        extra(bp, out)
    return out


def errors_of(issues: List[Issue]) -> List[Issue]:
    return [issue for issue in issues if issue.severity == ERROR]


def warnings_of(issues: List[Issue]) -> List[Issue]:
    return [issue for issue in issues if issue.severity == WARNING]
