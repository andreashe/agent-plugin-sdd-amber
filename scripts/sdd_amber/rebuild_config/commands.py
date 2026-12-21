"""``rebuild config [--from <file.json>] [--check]`` and ``rebuild scaffold`` (sections 5.9, 8.4)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from sdd_amber.blueprint import config as cfg
from sdd_amber.cli.registry import EXIT_FAIL, CommandError, Outcome, command, result_document
from sdd_amber.machine import jsonio
from sdd_amber.rebuild_config import model, preconditions, scaffold as scaffold_mod
from sdd_amber.runs import clock


def _configure_config(parser: Any) -> None:
    parser.add_argument("--from", dest="from_file", default=None, metavar="FILE",
                        help="write rebuild.md from a JSON document (after the preconditions)")
    parser.add_argument("--check", action="store_true",
                        help="only run the preconditions and print the proposals for the skill")


def _check_document(report: Dict[str, Any]) -> Dict[str, Any]:
    return jsonio.document("rebuild-preconditions", {
        "result": "stop" if report["stop"] else "ok", "stop": report["stop"], "errors": report["errors"],
        "inbox": {"state": report["inbox"]["state"], "open": report["inboxOpen"], "items": report["inboxItems"],
                  "override": report["inboxOverride"]},
        "rulesWithoutTest": report["rulesWithoutTest"], "reviewRules": report["reviewRules"],
        "shortcuts": report["shortcuts"], "proposal": report["proposal"], "note": report["note"]})


def _check_text(report: Dict[str, Any]) -> str:
    lines = ["rebuild preconditions: %s" % ("STOP: " + report["stop"] if report["stop"] else "ok")]
    lines.append("  rules without a test: %d%s" % (len(report["rulesWithoutTest"]), (
        " (" + ", ".join(report["rulesWithoutTest"][:15]) + ")") if report["rulesWithoutTest"] else ""))
    lines.append("  rules verified by review only: %d" % len(report["reviewRules"]))
    lines.append("  " + report["note"])
    shortcuts = report["shortcuts"]
    if shortcuts["rules"] or shortcuts["decisions"]:
        lines.append("  shortcuts: %s" % ", ".join(shortcuts["rules"] + shortcuts["decisions"]))
    lines.append("  proposed build order: %s" % ", ".join(report["proposal"]["buildOrder"]))
    return "\n".join(lines)


def _complete(data: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    data = dict(data)
    data.setdefault("created", clock.today())
    data.setdefault("blueprintFormat", cfg.format_version(config) or 1)
    data.setdefault("sourceVersion", str(config.get("projectVersion") or "0.0.0"))
    return jsonio.order_keys(data, model.TOP_KEYS)


@command("rebuild config", help="print rebuild.md as JSON, or write it from JSON (--from)", configure=_configure_config,
         changes=True)
def rebuild_config(ctx: Any, args: Any) -> Outcome:
    bp = ctx.blueprint
    if args.check:
        report = preconditions.check(bp)
        return Outcome(EXIT_FAIL if report["stop"] else 0, _check_text(report), _check_document(report))
    if args.from_file is None:
        try:
            data = model.read(bp.root)
        except model.ConfigError as exc:
            exit_code = 2 if exc.code == "rebuild-config-missing" else EXIT_FAIL
            raise CommandError(exc.code, "; ".join(exc.problems), "file:.amber/rebuild.md", exit_code)
        return Outcome(0, model.render_text(data).rstrip("\n"), data)
    path = Path(args.from_file)
    if not path.is_absolute():
        path = ctx.cwd / path
    try:
        data = _complete(model.load_json_file(path), bp.config)
    except model.ConfigError as exc:
        raise CommandError("usage" if exc.code == "usage" else "rebuild-config-invalid", "; ".join(exc.problems),
                           None, 2 if exc.code == "usage" else EXIT_FAIL)
    problems = model.semantic_problems(data, bp.area_folders, bp.layer_folders)
    if problems:
        raise CommandError("rebuild-config-invalid", "; ".join(problems), None, EXIT_FAIL)
    report = preconditions.check(bp, data)
    if report["stop"]:
        document = _check_document(report)
        return Outcome(EXIT_FAIL, "rebuild.md was not written: " + report["stop"], document, result="stop")
    changed = [model.write(bp.root, data)]
    document = dict(data)
    document["preconditions"] = _check_document(report)
    document["changed"] = changed
    return Outcome(0, _check_text(report), document, changed)


START_STEPS = [
    "Make sure the sdd-amber plugin is enabled for the target directory (it is when installed with user scope; "
    "otherwise install or enable it there).",
    "Open a new Claude Code session in the target directory{add_dir}.",
    "Recommended: use a permission mode that accepts file edits, because the rebuild writes many files "
    "(see docs/user/workflow-rebuild.md for the Bash rules the run asks for).",
    "Run /sdd-amber:rebuild.",
]


def start_instructions(data: Dict[str, Any], target: str) -> List[str]:
    add_dir = ""
    if data["options"]["oldCode"] == "reference-only":
        add_dir = " with `claude --add-dir %s` so the old code can be used as reference" % data["options"]["source"]
    lines = [text.replace("{add_dir}", add_dir) for text in START_STEPS]
    lines[1] = lines[1].replace("the target directory", "the target directory %s" % target)
    return lines


@command("rebuild scaffold", help="create the rebuild target from rebuild.md")
def rebuild_scaffold(ctx: Any, args: Any) -> Outcome:
    bp = ctx.blueprint
    try:
        data = model.read(bp.root)
    except model.ConfigError as exc:
        raise CommandError(exc.code, "; ".join(exc.problems), "file:.amber/rebuild.md",
                           2 if exc.code == "rebuild-config-missing" else EXIT_FAIL)
    try:
        result = scaffold_mod.scaffold(bp, data)
    except scaffold_mod.ScaffoldError as exc:
        raise CommandError(exc.code, exc.message, None, exc.exit_code)
    steps = start_instructions(data, result["target"])
    document = result_document("rebuild scaffold", [], target=result["target"], reset=result["reset"],
                               cleared=result["cleared"], files=result["files"], start=steps)
    text = ["created the rebuild target %s" % result["target"],
            "  %d rule(s) reset to planned; original status kept in .amber/rebuild-state.json" % len(result["reset"])]
    if result["cleared"]:
        text.append("  cleared technology settings: %s" % ", ".join(result["cleared"]))
    text.append("To start the rebuild:")
    text += ["  %d. %s" % (n, line) for n, line in enumerate(steps, 1)]
    return Outcome(0, "\n".join(text), document)
