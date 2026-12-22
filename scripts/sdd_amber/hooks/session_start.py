"""``hook session-start``: at most one line of plain text for the context (section 6.6)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from sdd_amber.hooks import common
from sdd_amber.hooks.common import HookInput

SEPARATOR = " \u00b7 "
LOCK_SECONDS = 3.0  # the hook has 10 seconds in total


def regenerate(root: Path) -> None:
    """Delete edit logs older than 7 days and rewrite ``inbox/status.json`` and ``.amber/status.json``.
    Each step on its own: one failure must not hide the session line."""
    common.delete_old_edit_logs(root)
    try:
        from sdd_amber.inbox import status as inbox_status
        inbox_status.refresh(root)
    except Exception:
        pass
    try:
        from sdd_amber.status.writer import write_status_json
        write_status_json(root)
    except Exception:
        pass


def migrate(root: Path) -> List[str]:
    """Bring an older blueprint up to the installed plugin and say so (migrate-10, migrate-11)."""
    from sdd_amber.migrate import auto
    try:
        done = auto.migrate_if_needed(root, timeout=LOCK_SECONDS)
    except Exception:  # the session line must still come
        return []
    if done is None:
        return []
    text = "blueprint updated to the installed plugin (backup %s)" % done["backup"]
    return [text + (", questions in %s" % done["noteFile"] if done["noteFile"] else "")]


def parts(root: Path, config: Dict[str, Any]) -> List[str]:
    """The parts of the line that apply, in the order of section 6.6."""
    from sdd_amber.blueprint import config as cfg
    from sdd_amber.blueprint.model import Blueprint
    from sdd_amber.platform import trust
    bp = Blueprint(root)
    found = []  # type: List[str]
    info = bp.inbox_summary()
    open_items = (info["itemsUnprocessed"] + info["questionsUnanswered"] + info["questionsAnswered"] +
                  info["questionsInvalid"] + (1 if info["requestsPending"] else 0))
    if open_items:
        text = "%d open inbox item%s" % (open_items, "" if open_items == 1 else "s")
        if info["questionsUnanswered"]:
            text += " (%d unanswered question%s)" % (info["questionsUnanswered"],
                                                     "" if info["questionsUnanswered"] == 1 else "s")
        found.append(text)
    planned = sum(1 for entry in bp.all_entries() if entry.status == "planned")
    if planned:
        found.append("%d planned rule%s" % (planned, "" if planned == 1 else "s"))
    if cfg.format_check(config) == "needs-migrate":
        found.append("blueprint format outdated, run /sdd-amber:migrate")
    if trust.has_commands(config) and not trust.is_trusted(root, config):
        found.append('project commands not trusted, run "sdd-amber trust"')
    if common.run_state_exists(root):
        from sdd_amber.runs import live
        found += live.session_parts(root)
    return found


def run(root: Path, config: Dict[str, Any], hook_input: HookInput) -> str:
    if not common.switch_on(config, "sessionStart"):
        return ""
    migrated = migrate(root)
    if migrated:
        config = common.load_config(root) or config
    regenerate(root)
    found = migrated + parts(root, config)
    if not found:
        return ""
    line = "sdd-amber: " + SEPARATOR.join(found)
    return common.clip(line.replace("\r", " ").replace("\n", " ")) + "\n"
