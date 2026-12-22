"""``hook stop``: "did the blueprint keep up?" (section 6.3, the nine steps in order).

Uses the per-session edit log of the post-edit hook. Neither runs tests nor reads git.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from sdd_amber.hooks import common
from sdd_amber.hooks.common import HookInput

UNCHANGED_PHRASE = "Blueprint unchanged:"


def progress_path(root: Path) -> Path:
    return common.state_dir(root) / "stop-progress.json"


def _forget_progress(root: Path) -> None:
    try:
        os.unlink(str(progress_path(root)))
    except OSError:
        pass


def run_step(root: Path, hook_input: HookInput) -> Optional[str]:
    """Step 2. ``None``: no run is running, go on with step 3. Otherwise the output ("" = allow the stop)."""
    if not common.run_state_exists(root):
        _forget_progress(root)
        return None
    from sdd_amber.runs import live
    marker = live.progress_marker(root)
    if marker is None:
        _forget_progress(root)
        return None
    session = hook_input.session_id
    current = {"kind": marker["kind"], "step": marker["step"], "ticked": marker["ticked"]}
    previous = common.read_json(progress_path(root))
    # "No previous block in this turn": outside a continuation (stop_hook_active false) a new turn starts.
    same = (hook_input.stop_hook_active and isinstance(previous, dict) and previous.get("sessionId") == session and
            all(previous.get(key) == value for key, value in current.items()))
    if same and marker.get("working"):
        # An agent works on the handed-out step, for example in the background: its notification wakes the loop
        # again. Waiting is not a stop without progress (hooks-68); the run stays running.
        return ""
    if same:
        try:
            live.pause_without_progress(root)
        except Exception:  # the stop is allowed in any case; the run state stays as it is
            pass
        _forget_progress(root)
        return ""
    stored = dict(current)
    stored["sessionId"] = session
    try:
        common.write_json(progress_path(root), stored)
    except OSError:
        pass
    # The run's own edits are its business; the blueprint check is skipped while it runs.
    common.clear_edit_log(root, session)
    return common.block(
        "A `%s` run is in progress (step `%s`). Continue the loop with `sdd-amber %s next`. If an agent is still "
        "working on the step in the background, wait for its notification and stop. If you cannot continue, "
        "say exactly why and stop." % (marker["kind"], marker["label"], marker["kind"]))


def area_of_path(config: Dict[str, Any], areas: List[str], rel: str) -> Optional[str]:
    """Which area owns a source file: ``areaPaths`` globs first, else a path segment (folder name or file name
    without extension) equal to the area ID (section 3.11)."""
    from sdd_amber.platform import globbing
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


def _listed(items: List[str], joiner: str = ", ") -> str:
    shown, more = common.split_result(items)
    return joiner.join(shown) + (" ... (+%d more)" % more if more else "")


def blueprint_check(root: Path, config: Dict[str, Any], hook_input: HookInput) -> str:
    """Steps 6 to 9."""
    from sdd_amber.platform import globbing
    session = hook_input.session_id
    files = common.read_edit_log(root, session)
    from sdd_amber.audit import status as audit_status
    from sdd_amber.blueprint.model import Blueprint
    bp = Blueprint(root)
    areas = bp.area_folders
    test_paths = [str(p) for p in config.get("testPaths", []) if isinstance(p, str)]
    source_areas = set()  # type: Set[str]
    spec_areas = set()    # type: Set[str]
    covered = set()       # type: Set[str]
    inbox_touched = False
    for rel in files:
        lowered = rel.lower() if os.name == "nt" else rel   # case-insensitive on Windows (hooks-7)
        if lowered.startswith(".amber/inbox/"):
            inbox_touched = True
            continue
        if lowered.startswith(".amber/behavior/"):
            parts = lowered.split("/")
            if len(parts) > 3:
                covered.add(parts[2])
                if parts[3] == "spec.md":
                    spec_areas.add(parts[2])
            continue
        if lowered.startswith(".amber/") or lowered.startswith("docs/") or globbing.match_any(test_paths, rel):
            continue
        area = area_of_path(config, areas, rel)
        if area is not None:
            source_areas.add(area)
    if inbox_touched:
        covered.update(areas)
    edited = source_areas | spec_areas
    uncovered = sorted(source_areas - covered)
    planned = []   # type: List[str]
    originless = []  # type: List[str]
    if edited:
        without_origin = set(audit_status.rules_without_origin(bp))
        for area in sorted(edited):
            item = bp.specs.get(area)
            if item is None:
                continue
            for entry in item.entries:
                # planned rules are the normal result of `resolve`; only code edited without promotion is news
                if entry.status == "planned" and area in source_areas:
                    planned.append(entry.id)
                if entry.id in without_origin:
                    originless.append(entry.id)
    common.clear_edit_log(root, session)
    parts_out = []  # type: List[str]
    if uncovered:
        paths_text = ", ".join("`.amber/behavior/%s/spec.md`" % area for area in uncovered)
        parts_out.append(
            "You changed code in `%s` but not the blueprint. Check whether %s or its decisions need an update. "
            "If behavior did not change (pure refactoring), end your answer with 'Blueprint unchanged: <reason>'."
            % (", ".join(uncovered), paths_text))
    if planned:
        parts_out.append(
            "These rules are still `planned`: `%s`. If their tests are green, run `sdd-amber rules promote %s`. "
            "If the feature is deliberately unfinished, say so." % (_listed(planned), _listed(planned, " ")))
    if originless:
        parts_out.append(
            "These rules have no audit event: `%s`. Record the request they came from with `sdd-amber audit new "
            "--kind feature` (summary and atomic requirements, not the user's wording)." % _listed(originless))
    return common.block("\n\n".join(parts_out)) if parts_out else ""


def run(root: Path, config: Dict[str, Any], hook_input: HookInput) -> str:
    # 1. switched off (no blueprint and a too-new format were handled by the dispatcher)
    if not common.switch_on(config, "stopCheck"):
        return ""
    # 2. a run is in progress
    outcome = run_step(root, hook_input)
    if outcome is not None:
        return outcome
    # 3. loop prevention
    if hook_input.stop_hook_active:
        return ""
    # 4. nothing edited
    session = hook_input.session_id
    if not common.read_edit_log(root, session):
        return ""
    # 5. the explicit "no blueprint impact" phrase
    if UNCHANGED_PHRASE in hook_input.text("last_assistant_message"):
        common.clear_edit_log(root, session)
        return ""
    # 6. to 9.
    return blueprint_check(root, config, hook_input)
