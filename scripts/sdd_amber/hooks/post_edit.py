"""``hook post-edit``: edit log, inbox status and lint on edit (section 6.4)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber.hooks import common
from sdd_amber.hooks.common import HookInput

EDIT_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
LINT_TIMEOUT = 60
LINT_OUTPUT_LIMIT = 4000
FAIL_LIMIT = 4   # from this consecutive failure on the hook stops blocking
REFORMAT_NOTE = "The file was reformatted; read it again before the next edit."


def edited_file(hook_input: HookInput) -> str:
    tool_input = hook_input.tool_input
    for key in ("file_path", "notebook_path", "path"):
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def _fingerprint(path: str) -> Optional[str]:
    try:
        with open(path, "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()
    except OSError:
        return None


def _lint_state_path(root: Path, session_id: str) -> Path:
    return common.state_dir(root) / ("lint-%s.json" % common.safe_name(session_id))


def _load_lint_state(root: Path, session_id: str) -> Dict[str, Any]:
    data = common.read_json(_lint_state_path(root, session_id))
    state = data if isinstance(data, dict) else {}
    if not isinstance(state.get("failures"), dict):
        state["failures"] = {}
    if not isinstance(state.get("missing"), list):
        state["missing"] = []
    return state


def matching_rule(config: Dict[str, Any], rel: str) -> Optional[Dict[str, Any]]:
    """The first ``lintRules`` entry whose glob matches ``rel`` (rule hooks-23)."""
    from sdd_amber.platform import globbing
    rules = config.get("lintRules")
    if not isinstance(rules, list):
        return None
    for rule in rules:
        if isinstance(rule, dict) and isinstance(rule.get("glob"), str) and globbing.match(rule["glob"], rel):
            return rule
    return None


def _argv(command: Any, absolute: str) -> Optional[List[str]]:
    if not isinstance(command, list) or not command or not all(isinstance(item, str) for item in command):
        return None
    return [item.replace("{file}", absolute) for item in command]


def lint(root: Path, config: Dict[str, Any], session_id: str, rel: str) -> Tuple[Optional[str], List[str]]:
    """Run the format and lint commands for ``rel``. Returns ``(block reason or None, notes)``."""
    from sdd_amber.platform import procs, trust
    if config.get("lintOnEdit") is not True or rel.startswith(".amber/"):
        return None, []
    if not trust.is_trusted(root, config):
        return None, []
    rule = matching_rule(config, rel)
    if rule is None:
        return None, []
    absolute = os.path.join(str(root), *rel.split("/"))
    state = _load_lint_state(root, session_id)
    notes = []  # type: List[str]
    problems = []  # type: List[str]
    before = _fingerprint(absolute)
    for kind in ("format", "lint"):
        argv = _argv(rule.get(kind), absolute)
        if argv is None:
            continue
        result = procs.run_command(argv, cwd=str(root), timeout=LINT_TIMEOUT)
        if result.timed_out:
            notes.append("The %s command for `%s` timed out after %d seconds and was skipped." %
                         (kind, rel, LINT_TIMEOUT))
        elif result.exit_code is None:
            tool = argv[0]
            if tool not in state["missing"]:
                state["missing"].append(tool)
                notes.append("Lint tool `%s` was not found, so `%s` was not %s. Install it or fix `lintRules` in "
                             ".amber/amber.json." % (tool, rel, "formatted" if kind == "format" else "linted"))
        elif result.exit_code != 0:
            output = (result.stdout + ("\n" if result.stdout and result.stderr else "") + result.stderr).strip()
            problems.append(output or "%s exited with code %d" % (" ".join(argv[:1]), result.exit_code))
    after = _fingerprint(absolute)
    reformatted = before is not None and after is not None and before != after
    reason = None  # type: Optional[str]
    if problems:
        count = int(state["failures"].get(rel) or 0) + 1
        state["failures"][rel] = count
        if count >= FAIL_LIMIT:
            notes.append("Linting still fails for `%s`. Stop retrying, record the problem in `.amber/inbox/` and "
                         "continue." % rel)
        else:
            text = "\n".join(problems)
            cut = len(text) > LINT_OUTPUT_LIMIT
            reason = "Linting `%s` reported problems:\n%s%s" % (
                rel, text[:LINT_OUTPUT_LIMIT], "\n[output cut to %d characters]" % LINT_OUTPUT_LIMIT if cut else "")
            if reformatted:
                reason += "\n" + REFORMAT_NOTE
    else:
        state["failures"].pop(rel, None)
    if reformatted and reason is None:
        notes.append(REFORMAT_NOTE)
    try:
        common.write_json(_lint_state_path(root, session_id), state)
    except OSError:
        pass
    return reason, notes


def run(root: Path, config: Dict[str, Any], hook_input: HookInput) -> str:
    if hook_input.tool_name not in EDIT_TOOLS:
        return ""
    rel = common.relative_path(root, edited_file(hook_input))
    if rel is None:
        return ""
    session_id = hook_input.session_id
    try:
        common.append_edit_log(root, session_id, rel)
    except OSError:
        pass
    if rel.startswith(".amber/inbox/"):
        from sdd_amber.inbox import status as inbox_status
        inbox_status.refresh(root)
    reason, notes = lint(root, config, session_id, rel)
    if reason is not None:
        if notes:
            reason += "\n" + "\n".join(notes)
        return common.block(reason)
    if notes:
        return json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                  "additionalContext": common.clip("\n".join(notes))}},
                          ensure_ascii=False)
    return ""
