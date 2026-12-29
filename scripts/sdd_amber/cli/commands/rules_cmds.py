"""``rules promote`` and ``preflight``."""
from __future__ import annotations

import argparse
import sys
from typing import Any, Dict, List

from sdd_amber import plugin_version
from sdd_amber.audit import evidence
from sdd_amber.blueprint import config as cfg
from sdd_amber.cli import promote as promote_mod
from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.init import refblocks
from sdd_amber.machine import jsonio


# --- rules promote -------------------------------------------------------------------------------------

def _promote_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("rules", nargs="*", metavar="rule-id")
    parser.add_argument("--area", help="promote the planned rules of this area or layer")
    parser.add_argument("--all-planned", action="store_true", help="promote every planned rule that passes")
    parser.add_argument("--reviewed", action="store_true", help="also promote Verify: review rules (needs --evidence)")
    parser.add_argument("--evidence", action="append", default=[], metavar="[RULE=]FILE:LINE[-LINE]",
                        help="place that shows a reviewed rule; without RULE= it counts for all given review rules")


def _evidence(bp, texts: List[str], selected) -> Dict[str, List[Dict[str, Any]]]:
    """``rule -> places`` from the ``--evidence`` options."""
    known = evidence.load(bp.root)["rules"]
    review = [entry.id for entry in selected if entry.verify == "review" or entry.id in known]
    found = {}  # type: Dict[str, List[Dict[str, Any]]]
    for text in texts:
        name, sep, rest = text.partition("=")
        targets, spot = ([name], rest) if sep and name in review else (review, text)
        place, problem = evidence.parse_place(bp.root, spot)
        if problem:
            raise CommandError("evidence", problem, exit_code=1)
        for rule_id in targets:
            found.setdefault(rule_id, []).append(place)
    return found


@command("rules promote", help="run the tests and set passing planned rules to implemented", configure=_promote_args,
         changes=True)
def rules_promote(ctx, args) -> Outcome:
    bp = ctx.blueprint
    if not (args.rules or args.area or args.all_planned):
        raise CommandError("usage", "give rule IDs, --area <area> or --all-planned")
    selected = promote_mod.select_rules(bp, args.rules, args.area, args.all_planned)
    if args.evidence and not args.reviewed:
        raise CommandError("usage", "--evidence belongs to --reviewed")
    places = _evidence(bp, args.evidence, selected)
    result = promote_mod.promote(bp, selected, args.reviewed, evidence=places)
    changed = list(result.changed)
    if result.promoted:
        from sdd_amber.blueprint import index as index_mod
        from sdd_amber.blueprint.model import Blueprint
        changed += [path for path in index_mod.regenerate(Blueprint(bp.root)) if path not in changed]
    lines = []
    if result.renewed:
        lines.append("evidence renewed: " + ", ".join(result.renewed))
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
        "unverified" if exit_code == 3 else "fail"), promoted=result.promoted,
        evidenceRenewed=result.renewed, notPromoted=result.not_promoted,
        testMode=result.mode, unverified=result.unverified)
    return Outcome(exit_code, "\n".join(lines), data, changed)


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


@command("preflight", help="start check of every skill: interpreter, blueprint, format, inbox, runs, models",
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
            "models": None, "migrated": None, "resolveFirst": False, "proceed": dict(_proceed(args.skill, False, "ok", True), readRulebook=False)})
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
    configured = cfg.has_commands(bp.config)
    inbox = bp.inbox_summary()
    open_items = inbox["itemsUnprocessed"] + inbox["questionsUnanswered"] + inbox["questionsInvalid"] + (
        1 if inbox["requestsPending"] else 0)
    run = {"inProgress": False, "kind": None, "state": None, "step": None}
    from sdd_amber.status.collect import _run_states
    for item in _run_states(bp):
        if item["state"] in ("running", "paused", "blocked"):
            run = {"inProgress": True, "kind": item["kind"], "state": item["state"], "step": item["step"]}
            break
    from sdd_amber.inbox import status as inbox_status
    waiting = inbox_status.waiting(bp)
    resolve_first = bool(waiting["wishes"] or waiting["answers"]) and not run["inProgress"]
    models = bp.config.get("models") if isinstance(bp.config.get("models"), dict) else {}
    proceed = _proceed(args.skill, True, format_state, config_ok)
    proceed["readRulebook"] = not reference["rulebookImport"]
    document.update({
        "blueprint": {"found": True, "root": str(bp.root), "formatVersion": cfg.format_version(bp.config),
                      "formatCheck": format_state},
        "referenceBlock": reference,
        "trust": {"state": "trusted" if configured else "none", "configured": configured},  # kept field (api-77)
        "inbox": dict(inbox, openItems=open_items, waiting=waiting), "resolveFirst": resolve_first,
        "run": run, "models": models, "migrated": migrated, "proceed": proceed})
    lines = ["blueprint: %s (format %s)" % (bp.root, format_state),
             "reference block: CLAUDE.md %s, AGENTS.md %s, rulebook import %s" % (
                 reference["claude"], reference["agents"], "yes" if reference["rulebookImport"] else "no"),
             "inbox: %s (%d open)" % (inbox["state"], open_items),
             "waiting for resolve: %s" % (", ".join(waiting["wishes"] + waiting["answers"]) or "nothing"),
             "run in progress: " + (run["kind"] + " " + run["state"] if run["inProgress"] else "no"),
             "proceed: %s" % ("yes" if proceed["allowed"] else "no - " + str(proceed["reason"]))]
    if migrated:
        lines.insert(0, "blueprint updated to the installed plugin; backup: %s" % migrated["backup"])
    return Outcome(0, "\n".join(lines), jsonio.document("preflight", document), migrated["changed"] if migrated else [])
