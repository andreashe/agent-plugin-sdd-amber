"""``hook pre-tool``: the guard (section 6.5). The policies live in :mod:`sdd_amber.hooks.guard`.

Prints ``{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
"permissionDecisionReason": "..."}}`` or nothing; never ``allow`` (rules hooks-43, hooks-44, hooks-F4).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from sdd_amber.hooks.common import HookInput, clip


def deny(reason: str) -> str:
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                              "permissionDecisionReason": clip(reason, 8000)}}, ensure_ascii=False)


def run(root: Path, config: Dict[str, Any], hook_input: HookInput) -> str:
    from sdd_amber.hooks.guard import evaluate
    reason = evaluate(str(root), config, hook_input.data)
    return deny(reason) if reason else ""
