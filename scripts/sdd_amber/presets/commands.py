"""Subcommands ``presets list`` and ``presets install`` (section 8.4, Presets)."""
from __future__ import annotations

import argparse
from typing import Any, Dict, List

from sdd_amber.cli.registry import CommandError, Outcome, command
from sdd_amber.machine import jsonio
from sdd_amber.presets import install as install_mod, sources


@command("presets list", help="list presets from user, team and built-in sources (first source wins)",
         blueprint="optional")
def presets_list_command(ctx, args) -> Outcome:
    data = sources.listing(ctx.root or ctx.cwd, ctx.blueprint.config if ctx.root else {})
    entries = {item["name"]: item for item in data["presets"]}
    lines = []  # type: List[str]
    if not data["presets"]:
        lines.append("no presets found")

    def describe(item: Dict[str, Any], indent: str) -> str:
        mark = "installed v%s" % item["installedVersion"] if item["installed"] else "not installed"
        text = "%s%s v%s (layer %s, %s, %s): %s" % (indent, item["name"], item["version"], item["layer"],
                                                      item["source"], mark, item["description"])
        for other in item["shadowed"]:
            text += "\n%s  shadowed: %s v%s in %s" % (indent, other["source"], other["version"], other["path"])
        return text
    for item in data["presets"]:
        if item["variantOf"] and item["variantOf"] in entries:
            continue
        lines.append(describe(item, ""))
        for variant in item["variants"]:
            lines.append(describe(entries[variant], "    variant: "))
    for item in data["invalid"]:
        lines.append("invalid preset %s (%s): %s" % (item["name"], item["source"], item["error"]))
    return Outcome(0, "\n".join(lines), jsonio.document("presets-list", data))


def _install_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("name", help="the preset name")
    parser.add_argument("--dry-run", action="store_true", help="print what would happen and write nothing")
    parser.add_argument("--run-setup", action="store_true",
                        help="also copy the preset's files and run its setup commands (only after the user confirmed)")


@command("presets install", help="install a preset into its layer; setup commands and file copies are only planned "
         "unless --run-setup is given", configure=_install_args, changes=True)
def presets_install_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    try:
        result = install_mod.install(bp, args.name, dry_run=args.dry_run, run_setup=args.run_setup)
    except install_mod.PresetError as exc:
        raise CommandError(exc.code, exc.message, exc.ref, exit_code=1)
    lines = ["%s preset %s v%s (layer %s)%s" % ({"installed": "installed", "unchanged": "unchanged:", "completed": "completed",
                                                  "conflict": "conflict for"}[result["action"]], result["name"],
                                                 result["version"], result["layer"], " [dry run]" if args.dry_run else "")]
    if result["reason"]:
        lines.append("  " + result["reason"])
    if result["conflictFile"]:
        lines.append("  conflict note: %s%s" % (result["conflictFile"], "" if result["conflictCreated"] else " (exists)"))
    if result["action"] in ("installed", "completed"):
        if result["decision"]:
            lines.append("  decision: %s" % result["decision"])
        for item in result["amberJson"]["replaced"]:
            lines.append("  amber.json %s: %r would be replaced by %r" % (item["key"], item["old"], item["new"]))
        keys = list(result["amberJson"]["apply"])
        if keys:
            lines.append("  amber.json keys: %s" % ", ".join(keys))
        for step in result["setup"]:
            lines.append("  setup: %s -> %s" % (step["description"], " ".join(step["command"])))
        for item in result["files"]:
            lines.append("  file: %s (%s)" % (item["to"], item["status"]))
        if result["noLanguage"]:
            lines.append("  no language known yet: tools stay 'None chosen yet.'; run this again once the language is known "
                         "(project files or layers/tech); nothing to answer")
        if result["trustRequired"]:
            lines.append("  project commands changed: show them to the user, then run `sdd-amber trust`")
        if (result["setup"] or result["files"]) and not args.run_setup:
            lines.append("  nothing was run or copied; after confirmation use --run-setup")
    failed = [run for run in result["setupRun"] if not run["ok"]]
    code = 1 if failed else 0
    for run in failed:
        lines.append("  setup command failed (%s): %s" % (run["exitCode"] if run["exitCode"] is not None else run["error"],
                                                          " ".join(run["command"])))
    return Outcome(code, "\n".join(lines), jsonio.document("presets-install", result), changed=result["changed"])
