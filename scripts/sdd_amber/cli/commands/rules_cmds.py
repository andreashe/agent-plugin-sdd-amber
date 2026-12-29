"""``rules promote``, ``trust``, ``preflight``."""
from __future__ import annotations

import argparse
import sys
from typing import Any, Dict, List

from sdd_amber import plugin_version
from sdd_amber.blueprint import config as cfg
from sdd_amber.cli import promote as promote_mod
from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.init import refblocks
from sdd_amber.machine import jsonio
from sdd_amber.platform import trust as trust_mod


# --- rules promote -------------------------------------------------------------------------------------

def _promote_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("rules", nargs="*", metavar="rule-id")
    parser.add_argument("--area", help="promote the planned rules of this area or layer")
    parser.add_argument("--all-planned", action="store_true", help="promote every planned rule that passes")
    parser.add_argument("--reviewed", action="store_true", help="also promote Verify: review rules")


@command("rules promote", help="run the tests and set passing planned rules to implemented", configure=_promote_args,
         changes=True)
def rules_promote(ctx, args) -> Outcome:
    bp = ctx.blueprint
    if not (args.rules or args.area or args.all_planned):
        raise CommandError("usage", "give rule IDs, --area <area> or --all-planned")
    selected = promote_mod.select_rules(bp, args.rules, args.area, args.all_planned)
    result = promote_mod.promote(bp, selected, args.reviewed)
    changed = list(result.changed)
    if result.promoted:
        from sdd_amber.blueprint import index as index_mod
        from sdd_amber.blueprint.model import Blueprint
        changed += [path for path in index_mod.regenerate(Blueprint(bp.root)) if path not in changed]
    lines = []
    if result.promoted:
        lines.append("promoted to implemented: " + ", ".join(result.promoted))
    for item in result.not_promoted:
        lines.append("stays planned: %s (%s)" % (item["rule"], item["reason"]))
    if not selected:
        lines.append("no planned rules selected")
    if result.mode:
        lines.append("test result mode: " + result.mode)
    if result.unverified:
        exit_code = 3
    elif any(not item["reason"].startswith("status is") for item in result.not_promoted):
        exit_code = 1
    else:
        exit_code = 0
    data = result_document("rules promote", changed, "ok" if exit_code == 0 else (
        "unverified" if exit_code == 3 else "fail"), promoted=result.promoted, notPromoted=result.not_promoted,
        testMode=result.mode, unverified=result.unverified)
    return Outcome(exit_code, "\n".join(lines), data, changed)


# --- trust ----------------------------------------------------------------------------------------------

def _trust_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--check", action="store_true", help="only report whether the commands are trusted")


def _commands_text(commands: Dict[str, Any]) -> str:
    lines = []
    for key, value in commands.items():
        lines.append("  %s: %s" % (key, "-" if value in (None, [], "") else
                                    __import__("json").dumps(value, ensure_ascii=False)))
    return "\n".join(lines)


@command("trust", help="print the project commands and notification targets of amber.json and store their hash (--check only reports)",
         configure=_trust_args, changes=True)
def trust_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    commands = trust_mod.command_keys_of(bp.config)
    digest = trust_mod.compute_hash(bp.config)
    configured = trust_mod.has_commands(bp.config)
    trusted_before = trust_mod.is_trusted(bp.root, bp.config)
    header = "Project commands and notification targets in amber.json:\n" if "notifications" in commands \
        else "Project commands in amber.json:\n"
    header += _commands_text(commands)
    if args.check:
        state = "trusted" if (trusted_before or not configured) else "not trusted"
        data = jsonio.document("trust", {"trusted": bool(trusted_before or not configured), "configured": configured,
                                         "hash": digest, "storedHash": trust_mod.stored_hash(bp.root),
                                         "commands": commands, "stored": False})
        return Outcome(0 if (trusted_before or not configured) else 1, "%s\n%s" % (header, state), data)
    changed = []  # type: List[str]
    if not trusted_before:
        trust_mod.store_trust(bp.root, bp.config)
        changed.append(".amber/.state/trust.json")
    data = jsonio.document("trust", {"trusted": True, "configured": configured, "hash": digest,
                                     "storedHash": digest, "commands": commands, "stored": bool(changed)})
    text = "%s\n%s" % (header, "trust stored" if changed else "already trusted")
    return Outcome(0, text, data, changed)


# --- preflight ------------------------------------------------------------------------------------------

def _preflight_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--skill", required=True, help="name of the skill that asks")


def _proceed(skill: str, found: bool, format_state: str, config_ok: bool) -> Dict[str, Any]:
    if not found:
        if skill == "init":
            return {"allowed": True, "action": "proceed", "reason": None}
        return {"allowed": False, "action": "init", "reason": "no blueprint found; run /sdd-amber:init"}
    if not config_ok:
        return {"allowed": skill in ("init", "status"), "action": "validate",
                "reason": "amber.json is missing or invalid; run sdd-amber validate"}
    if format_state == "too-new":
        return {"allowed": False, "action": "update-plugin",
                "reason": "the blueprint was written by a newer plugin version; update the plugin"}
    if format_state == "needs-migrate" and skill not in ("migrate", "status"):
        return {"allowed": False, "action": "migrate", "reason": "the blueprint format is outdated; run /sdd-amber:migrate"}
    return {"allowed": True, "action": "proceed", "reason": None}


@command("preflight", help="start check of every skill: interpreter, blueprint, format, trust, inbox, runs, models",
         configure=_preflight_args, blueprint="optional")
def preflight(ctx, args) -> Outcome:
    version = "%d.%d.%d" % sys.version_info[:3]
    python = {"found": True, "version": version, "ok": sys.version_info >= (3, 9)}
    found = ctx.root is not None
    document = {"skill": args.skill, "pluginVersion": plugin_version(), "python": python}  # type: Dict[str, Any]
    if not found:
        document.update({
            "blueprint": {"found": False, "root": None, "formatVersion": None, "formatCheck": None},
            "referenceBlock": None, "trust": None, "inbox": None, "run": {"inProgress": False, "kind": None,
                                                                         "state": None, "step": None},
            "models": None, "migrated": None, "proceed": dict(_proceed(args.skill, False, "ok", True), readRulebook=False)})
        text = "no blueprint found\n" + document["proceed"]["reason"] if args.skill != "init" else "no blueprint yet"
        return Outcome(0, text, jsonio.document("preflight", document))
    from sdd_amber.runs import skill_progress
    migrated = None
    if args.skill != "migrate":
        from sdd_amber.migrate import auto
        migrated = auto.migrate_if_needed(ctx.root)
    try:
        skill_progress.begin(ctx.root, args.skill, first="preflight")  # progress.json for every phase
    except (OSError, ValueError):
        pass
    bp = ctx.blueprint
    config_ok = bp.config_error is None
    format_state = cfg.format_check(bp.config) if config_ok else "needs-migrate"
    reference = refblocks.reference_status(bp.root)
    configured = trust_mod.has_commands(bp.config)
    trusted = trust_mod.is_trusted(bp.root, bp.config)
    trust_state = "none" if not configured else ("trusted" if trusted else "untrusted")
    inbox = bp.inbox_summary()
    open_items = inbox["itemsUnprocessed"] + inbox["questionsUnanswered"] + inbox["questionsInvalid"] + (
        1 if inbox["requestsPending"] else 0)
    run = {"inProgress": False, "kind": None, "state": None, "step": None}
    from sdd_amber.status.collect import _run_states
    for item in _run_states(bp):
        if item["state"] in ("running", "paused", "blocked"):
            run = {"inProgress": True, "kind": item["kind"], "state": item["state"], "step": item["step"]}
            break
    models = bp.config.get("models") if isinstance(bp.config.get("models"), dict) else {}
    proceed = _proceed(args.skill, True, format_state, config_ok)
    proceed["readRulebook"] = not reference["rulebookImport"]
    document.update({
        "blueprint": {"found": True, "root": str(bp.root), "formatVersion": cfg.format_version(bp.config),
                      "formatCheck": format_state},
        "referenceBlock": reference,
        "trust": {"state": trust_state, "configured": configured},
        "inbox": dict(inbox, openItems=open_items),
        "run": run, "models": models, "migrated": migrated, "proceed": proceed})
    lines = ["blueprint: %s (format %s)" % (bp.root, format_state),
             "reference block: CLAUDE.md %s, AGENTS.md %s, rulebook import %s" % (
                 reference["claude"], reference["agents"], "yes" if reference["rulebookImport"] else "no"),
             "command trust: " + trust_state,
             "inbox: %s (%d open)" % (inbox["state"], open_items),
             "run in progress: " + (run["kind"] + " " + run["state"] if run["inProgress"] else "no"),
             "proceed: %s" % ("yes" if proceed["allowed"] else "no - " + str(proceed["reason"]))]
    if migrated:
        lines.insert(0, "blueprint updated to the installed plugin; backup: %s" % migrated["backup"])
    return Outcome(0, "\n".join(lines), jsonio.document("preflight", document), migrated["changed"] if migrated else [])
