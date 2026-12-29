"""Subcommands ``notify send|status|session``."""
from __future__ import annotations

import argparse
import os
from typing import Any, Dict, List, Optional

from sdd_amber.blueprint.config import notification_issues
from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.notify import config as targets_mod, documents, publish as publish_mod, session as session_mod
from sdd_amber.platform import trust


def _send_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--target", default=None, help="only this target")
    parser.add_argument("--dry-run", action="store_true", help="show the messages instead of sending them")


def _active_targets(config: Dict[str, Any], wanted: Optional[str]) -> List[Dict[str, Any]]:
    problems = notification_issues(config)
    if problems:
        raise CommandError("config-notification", problems[0], exit_code=1)
    if wanted is not None and wanted not in [t.get("name") for t in targets_mod.targets(config)]:
        raise CommandError("unknown-target", "amber.json has no notification target named %s" % wanted, exit_code=1)
    return [t for t in targets_mod.active(config, os.environ) if wanted in (None, t["name"])]


def _dry_run(root, chosen: List[Dict[str, Any]]) -> Outcome:
    session = session_mod.read(root)
    planned = []
    for target in chosen:
        items = documents.changed(root, target["send"], {}, True)
        planned.append({"target": target["name"],
                        "messages": [d.document for d in publish_mod.deliveries(target, items, session)]})
    lines = ["%s: %s" % (p["target"], ", ".join(m["type"] for d in p["messages"] for m in d["messages"])
                         or "nothing to send") for p in planned]
    return Outcome(0, "\n".join(lines) or "no active target",
                   result_document("notify send", [], dryRun=True, deliveries=planned))


@command("notify send", help="deliver all selected documents now, changed or not (--dry-run only shows them)",
         configure=_send_args)
def notify_send(ctx, args) -> Outcome:
    config = ctx.blueprint.config
    chosen = _active_targets(config, args.target)
    if args.dry_run:
        return _dry_run(ctx.root, chosen)
    if chosen and not trust.is_trusted(ctx.root, config):
        raise CommandError("not-trusted", "the notification targets are not confirmed: review them in amber.json, then "
                           "run sdd-amber trust", exit_code=1)
    results = publish_mod.publish(ctx.root, config, force=True, only=args.target)
    failed = any(r["result"] == "failed" for r in results)
    lines = ["%s: %s" % (r["target"], r["error"] or "%d document(s) delivered" % r["documents"]) for r in results]
    data = result_document("notify send", [], "fail" if failed else "ok", dryRun=False, deliveries=results)
    return Outcome(1 if failed else 0, "\n".join(lines) or "nothing to send", data)


def _row(target: Dict[str, Any], entry: Dict[str, Any], trusted: bool) -> Dict[str, Any]:
    reason = None
    if target.get("enabled") is not True:
        reason = "off"
    elif not targets_mod.conditions_met(target, os.environ):
        reason = "environment"
    elif not trusted:
        reason = "not-trusted"
    return {"target": target.get("name"), "type": target.get("type"), "send": target.get("send"),
            "active": reason is None, "inactiveReason": reason, "lastDeliveryAt": entry.get("lastDeliveryAt"),
            "failures": entry.get("failures") or 0, "lastError": entry.get("lastError")}


def _row_text(row: Dict[str, Any]) -> str:
    return "%s (%s): %s, last delivery %s%s" % (
        row["target"], row["type"], "active" if row["active"] else "inactive (%s)" % row["inactiveReason"],
        row["lastDeliveryAt"] or "never", ", error: " + row["lastError"]["message"] if row["lastError"] else "")


@command("notify status", help="show every notification target: active or not, last delivery, last error")
def notify_status(ctx, args) -> Outcome:
    config, state = ctx.blueprint.config, publish_mod.load_state(ctx.root)
    trusted, session = trust.is_trusted(ctx.root, config), session_mod.read(ctx.root)
    rows = [_row(t, state.get(t.get("name")) or {}, trusted) for t in targets_mod.targets(config)]
    text = "\n".join(["session: %s" % (session or "none")] + [_row_text(row) for row in rows])
    return Outcome(0, text, result_document("notify status", [], runtimeSessionId=session, targets=rows))


def _session_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("id", nargs="?", default=None, help="the runtime session ID to record")
    parser.add_argument("--clear", action="store_true", help="forget the recorded session")


@command("notify session", help="record the runtime session ID that every delivery carries, or show it",
         configure=_session_args)
def notify_session(ctx, args) -> Outcome:
    if args.clear and args.id:
        raise CommandError("usage", "give an ID or --clear, not both")
    if args.clear:
        session_mod.clear(ctx.root)
    elif args.id:
        try:
            session_mod.store(ctx.root, args.id)
        except ValueError as exc:
            raise CommandError("session-invalid", str(exc), exit_code=1)
    current = session_mod.read(ctx.root)
    return Outcome(0, "session: %s" % (current or "none"),
                   result_document("notify session", [], runtimeSessionId=current))
