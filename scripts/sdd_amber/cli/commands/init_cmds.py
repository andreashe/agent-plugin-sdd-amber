"""``init-blueprint``, ``area add``, ``layer add``, ``detect``, ``status``."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.init import create, detect as detect_mod, refblocks, testsetup
from sdd_amber.machine import jsonio


def _init_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--repair", action="store_true", help="add missing standard files only")
    parser.add_argument("--name", help="project name for overview.md (default: the folder name)")
    parser.add_argument("--description", help="what and why, for overview.md")
    parser.add_argument("--no-reference-blocks", action="store_true", help="do not touch CLAUDE.md and AGENTS.md")


@command("init-blueprint", help="create .amber/ from the templates (never overwrites; --repair adds missing files)",
         configure=_init_args, blueprint="none", changes=True)
def init_blueprint(ctx, args) -> Outcome:
    root = Path(ctx.cwd)
    ctx.root = root
    result = create.init_blueprint(root, args.name, args.description, args.repair)
    changed = list(result["changed"])  # type: List[str]
    if (result["created"] or args.repair) and not args.no_reference_blocks:
        changed += refblocks.write_reference_blocks(root, only_missing=not result["created"])
    setup = {}  # type: dict
    if (result["created"] or args.repair) and (root / ".amber" / "amber.json").is_file():
        # No dialog: store the detected test setup (if any) and trust it. The summary names what was chosen.
        setup = testsetup.configure(root, use_tech_layer=False)
        changed += setup["changed"]
    if result["created"]:  # a repair or a second run changes nothing (init-22)
        from sdd_amber.runs import skill_progress
        try:
            skill_progress.begin(root, "init")
            skill_progress.step(root, "create")
            skill_progress.step(root, "verify")
        except (OSError, ValueError):
            pass
    if result["existed"] and not args.repair:
        text = "a blueprint already exists here; nothing changed (use --repair to add missing standard files)"
    elif not changed:
        text = "nothing to add: all standard files exist"
    else:
        text = "blueprint created" if result["created"] else "missing standard files added"
    if setup.get("testCommand") and setup.get("changed"):
        text += "; test command set to `%s` (%s)%s" % (" ".join(setup["testCommand"]), setup["source"],
                                                          ", trusted" if setup["trusted"] else "")
    data = result_document("init-blueprint", changed, created=bool(result["created"]),
                           existed=bool(result["existed"]), repair=bool(args.repair),
                           testSetup={k: setup.get(k) for k in ("source", "testCommand", "testPaths", "trusted")}
                           if setup.get("changed") else None)
    if not changed:
        ctx.root = root if (root / ".amber" / "amber.json").is_file() else None
    return Outcome(0, text, data, changed)


def _area_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("name")
    parser.add_argument("--description", default=None)
    parser.add_argument("--keywords", default=None)


@command("area add", help="create an area with the standard files and an overview row", configure=_area_args,
         changes=True)
def area_add(ctx, args) -> Outcome:
    try:
        changed = create.add_area(ctx.blueprint, args.name, args.description, args.keywords)
    except create.CreateError as exc:
        raise CommandError(exc.code, exc.message, "area:" + args.name, exit_code=1)
    return Outcome(0, "area %s created; describe it in behavior/overview.md and its spec.md" % args.name,
                   result_document("area add", changed, ref="area:" + args.name), changed)


def _layer_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("name")
    parser.add_argument("--purpose", default=None)


@command("layer add", help="create a layer with the standard files and register it in amber.json",
         configure=_layer_args, changes=True)
def layer_add(ctx, args) -> Outcome:
    try:
        changed = create.add_layer(ctx.blueprint, args.name, args.purpose)
    except create.CreateError as exc:
        raise CommandError(exc.code, exc.message, "layer:" + args.name, exit_code=1)
    return Outcome(0, "layer %s created" % args.name, result_document("layer add", changed, ref="layer:" + args.name),
                   changed)


@command("detect", help="detect languages, test command, test paths, JUnit options and lint tools (runs nothing)",
         blueprint="none")
def detect_command(ctx, args) -> Outcome:
    found = detect_mod.detect(ctx.root or ctx.cwd)
    lines = ["languages: " + (", ".join(found["languages"]) or "none detected"),
             "test command: " + (" ".join(found["testCommand"]) if found["testCommand"] else "not detected"),
             "test paths: " + (", ".join(found["testPaths"]) or "not detected"),
             "test report: " + (found["testReport"]["path"] if found["testReport"] else "none"),
             "lint tools: " + (", ".join(found["lintTools"]) or "none"),
             "confidence: " + found["confidence"]]
    lines += ["note: " + note for note in found["notes"]]
    if found["proposedAreaPaths"]:
        lines.append("proposed area paths: " + ", ".join("%s=%s" % (k, v[0]) for k, v in found["proposedAreaPaths"].items()))
    return Outcome(0, "\n".join(lines), jsonio.document("detect", found))
