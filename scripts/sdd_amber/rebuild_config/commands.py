"""``rebuild config`` (print), ``rebuild export`` and ``rebuild import``."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from sdd_amber.cli.registry import EXIT_CANNOT_RUN, EXIT_FAIL, CommandError, Outcome, command, result_document
from sdd_amber.init import create
from sdd_amber.rebuild_config import export as export_mod, importer, model


@command("rebuild config", help="print rebuild.md as JSON")
def rebuild_config(ctx: Any, args: Any) -> Outcome:
    try:
        data = model.read(ctx.blueprint.root)
    except model.ConfigError as exc:
        exit_code = EXIT_CANNOT_RUN if exc.code == "rebuild-config-missing" else EXIT_FAIL
        raise CommandError(exc.code, "; ".join(exc.problems), "file:.amber/rebuild.md", exit_code)
    return Outcome(0, model.render_text(data).rstrip("\n"), data)


# --- export -------------------------------------------------------------------------------------------------------

def _aspect_lines(aspects: List[Dict[str, Any]]) -> List[str]:
    lines = []
    for number, item in enumerate(aspects, 1):
        rules = "; ".join(rule["text"] for rule in item["rules"][:2])
        detail = item["current"] or rules or "not detected"
        lines.append("  %d. %s (%s): %s" % (number, item["title"], item["id"], detail))
    return lines


@command("rebuild export", help="write everything a rebuild needs into .amber/rebuild/export/", changes=True)
def rebuild_export(ctx: Any, args: Any) -> Outcome:
    root = ctx.blueprint.root
    try:
        result = export_mod.export(root)
    except export_mod.ExportStopped as exc:
        lines = ["nothing was exported: " + exc.reason]
        lines += ["  %s (%s%s)" % (e["message"], e.get("path"), ":%s" % e["line"] if e.get("line") else "")
                  for e in exc.errors]
        return Outcome(EXIT_FAIL, "\n".join(lines), result_document(
            "rebuild export", [], "stop", stop=exc.reason, errors=exc.errors))
    folder = root / ".amber" / "rebuild" / "export"
    info = {key: result[key] for key in ("aspects", "openInbox", "rulesWithoutTest", "reviewRules", "shortcuts")}
    document = result_document("rebuild export", result["changed"], folder=export_mod.FOLDER, path=str(folder), **info)
    lines = ["exported to %s" % folder, "aspects:"] + _aspect_lines(result["aspects"])
    lines.append("open inbox items: %s" % (", ".join(result["openInbox"]) or "none"))
    lines.append("for information: %d rule(s) without a test, %d verified by review only, %d shortcut(s)" % (
        len(result["rulesWithoutTest"]), len(result["reviewRules"]),
        len(result["shortcuts"]["rules"]) + len(result["shortcuts"]["decisions"])))
    lines.append("next: read %s/%s" % (export_mod.FOLDER, export_mod.START))
    return Outcome(0, "\n".join(lines), document, result["changed"])


# --- import -------------------------------------------------------------------------------------------------------

def _configure_import(parser: Any) -> None:
    parser.add_argument("--check", action="store_true", help="only show the export and its aspects; write nothing")
    parser.add_argument("--change", action="append", default=[], metavar="ASPECT[=WISH]",
                        help="an aspect to change, with an optional wish (repeatable); without it everything is kept")
    parser.add_argument("--answers", default=None, metavar="FILE",
                        help="JSON answers (schema answers-rebuild-import); --change adds to them")
    parser.add_argument("--replace", action="store_true",
                        help="replace a blueprint that already has content (a backup is made first)")


def _check_outcome(document: Dict[str, Any]) -> Outcome:
    source = document["export"]
    lines = ["export of %s, version %s, created %s" % (source["name"], source["sourceVersion"], source["created"]),
             "aspects:"] + _aspect_lines(document["aspects"])
    lines.append("open inbox items: %s" % (", ".join(document["openInbox"]) or "none"))
    lines.append("your material: %s" % (", ".join(document["material"]) or "none"))
    if not document["project"]["empty"]:
        lines.append("this project already has %(rules)d rules, %(decisions)d decisions and %(events)d audit events; "
                     "the import needs --replace (a backup is made)" % document["project"])
    return Outcome(0, "\n".join(lines), document)


def _import_text(result: Dict[str, Any]) -> str:
    chosen = result["defaults"]
    free = [name for name, value in result["layers"].items() if value == "free"]
    lines = ["imported the blueprint of %s: %d rule(s) to build" % (result["source"], result["toBuild"]),
             "layers set free: %s" % (", ".join(free) or "none, everything as it was"),
             "defaults: old code %s, pause after architecture %s, review at the end %s, models %s" % (
                 chosen["oldCode"], "yes" if chosen["pauseAfterArchitect"] else "no",
                 "yes" if chosen["reviewAtEnd"] else "no",
                 ", ".join("%s %s" % pair for pair in chosen["models"].items()))]
    if result["backup"]:
        lines.append("backup of the former blueprint: " + result["backup"])
    return "\n".join(lines + ["next:"] + ["  %d. %s" % pair for pair in enumerate(result["next"], 1)])


@command("rebuild import", help="prepare this project for a rebuild from the export in .amber/rebuild/import/",
         configure=_configure_import, changes=True)
def rebuild_import(ctx: Any, args: Any) -> Outcome:
    bp = ctx.blueprint
    try:
        if args.check:
            return _check_outcome(importer.check(bp))
        answers = {}  # type: Dict[str, Any]
        if args.answers:
            path = Path(args.answers)
            answers = importer.load_answers(path if path.is_absolute() else ctx.cwd / path)
        answers["change"] = dict(answers.get("change") or {}, **importer.parse_change(args.change))
        result = importer.run(bp, answers, args.replace or bool(answers.get("replace")))
    except importer.ImportFailed as exc:
        if exc.code == "import-empty":
            create.ensure_import_folder(bp.root)
        raise CommandError(exc.code, exc.message, None, EXIT_CANNOT_RUN if exc.code == "usage" else EXIT_FAIL)
    document = result_document("rebuild import", **result)
    return Outcome(0, _import_text(result), document, result["changed"])
