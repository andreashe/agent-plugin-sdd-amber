"""Subcommands ``inbox status|answer|add|number|take-requests|archive`` (section 8.4)."""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any, Dict, List

from sdd_amber.audit import evidence, lines as wish_lines
from sdd_amber.blueprint import inbox as inbox_parse
from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.inbox import exchange, ops, status as inbox_status
from sdd_amber.machine import jsonio, refs
from sdd_amber.platform.fsio import read_text_lf


def _wrap(function):
    try:
        return function()
    except ops.InboxError as exc:
        exit_code = 2 if exc.code == "usage" else 1
        raise CommandError(exc.code, exc.message, exc.ref, exit_code=exit_code)


# --- status ---------------------------------------------------------------------------------------------

def _status_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--write", action="store_true", help="only rewrite .amber/inbox/status.json")
    parser.add_argument("--exit-zero", action="store_true",
                        help="always exit 0 on success (the state is in the output); skills use this so that Claude "
                             "Code does not show a failed command for the states needs-user and needs-resolve")


def _status_text(bp, document: Dict[str, Any]) -> str:
    counts = document["counts"]
    lines = ["inbox: %s" % document["state"],
             "questions: %d unanswered, %d answered, %d invalid, %d skipped" % (
                 counts["questionsUnanswered"], counts["questionsAnswered"], counts["questionsInvalid"],
                 counts["questionsSkipped"]),
             "items: %d unprocessed; requests.md: %s" % (counts["itemsUnprocessed"],
                                                          "pending" if counts["requestsPending"] else "blank")]
    action = document["nextAction"]
    if action["hint"]:
        lines.append("next: " + action["hint"])
    groups = {}  # type: Dict[str, List[str]]
    for item in document["items"]:
        for area in item["areas"] or ["(no area)"]:
            groups.setdefault(area, []).append("%s (%s, %s)" % (item["path"].rsplit("/", 1)[-1], item["kind"], item["source"]))
    for area in sorted(groups):
        lines.append("%s: %s" % (area, ", ".join(groups[area])))
    for question in document["questions"]:
        if question["answerState"] in ("unanswered", "invalid"):
            lines.append("%s [%s] %s -> %s" % (question["id"], question["answerState"], question["title"],
                                                " ".join(question["answerCommand"])))
    return "\n".join(lines)


@command("inbox status", help="inbox state, files and questions; exit 0 empty/idle, 10 needs-user, 11 needs-resolve",
         configure=_status_args)
def inbox_status_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    if args.write or ctx.json:
        _, document = inbox_status.write_document(bp)
    else:
        document = inbox_status.build_document(bp)
    code = 0 if (args.write or args.exit_zero) else inbox_status.exit_code_of(document["state"])
    if args.write:
        return Outcome(0, "wrote .amber/inbox/status.json (%s)" % document["state"], document)
    return Outcome(code, _status_text(bp, document), document)


# --- answer ---------------------------------------------------------------------------------------------

_FLAGS = {"--select": ("select", True), "--none": ("none", False), "--text": ("text", True),
          "--other": ("other", True), "--skip": ("skip", False), "--drop": ("drop", False),
          "--clear": ("clear", False)}


def _answer_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("groups", nargs=argparse.REMAINDER,
                        help="<question-id> (--select <key>[,<key>...] | --none | --text <text> | --other <text> | "
                             "--skip | --drop | --clear), repeatable for several questions")


def parse_groups(tokens: List[str]) -> List[ops.AnswerRequest]:
    requests = []  # type: List[ops.AnswerRequest]
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if not re.match(r"^[Qq]\d+$", token):
            raise CommandError("usage", "expected a question ID like Q7, found %r" % token)
        qid = "Q" + token[1:]
        index += 1
        if index >= len(tokens) or tokens[index] not in _FLAGS:
            raise CommandError("usage", "%s needs one of --select, --none, --text, --other, --skip, --drop, --clear" % qid)
        form, has_value = _FLAGS[tokens[index]]
        index += 1
        value = None
        if has_value:
            if index >= len(tokens):
                raise CommandError("usage", "%s needs a value" % tokens[index - 1])
            value = tokens[index]
            index += 1
        if index < len(tokens) and tokens[index] in _FLAGS:
            raise CommandError("usage", "%s: only one answer form per question" % qid)
        requests.append(ops.AnswerRequest(qid, form, value))
    if not requests:
        raise CommandError("usage", "usage: sdd-amber inbox answer Q7 --select a [Q8 --select a,c ...]")
    return requests


@command("inbox answer", help="answer questions in questions.md: Q7 --select a [Q8 --select a,c ...]",
         configure=_answer_args, changes=True)
def inbox_answer(ctx, args) -> Outcome:
    tokens = list(args.groups)
    if "--json" in tokens:           # a trailing --json is swallowed by the group list
        tokens.remove("--json")
        ctx.json = True
    requests = parse_groups(tokens)
    bp = ctx.blueprint
    ids = _wrap(lambda: ops.apply_answers(bp, requests))
    path, document = inbox_status.write_document(bp)
    wanted = {q["id"]: q for q in document["questions"]}
    updated = [wanted[qid] for qid in ids if qid in wanted]
    changed = [".amber/inbox/questions.md"]
    text = "\n".join("%s: %s" % (q["id"], _describe(q)) for q in updated)
    data = result_document("inbox answer", changed, questions=updated)
    return Outcome(0, text, data, changed)


def _describe(question: Dict[str, Any]) -> str:
    answer = question["answer"]
    if isinstance(answer, dict):
        for key in ("keys", "text", "other"):
            if key in answer:
                return "%s %s" % (key, answer[key] if key != "keys" else (", ".join(answer[key]) or "none"))
    return answer if isinstance(answer, str) else question["answerState"]


# --- add ------------------------------------------------------------------------------------------------

def _add_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--text", default=None, help="the note")
    parser.add_argument("--file", default=None, help="read the note from this file")
    parser.add_argument("--kind", default="note", choices=list(ops.KINDS_ADD))
    parser.add_argument("--areas", default="", help="area or layer IDs, comma-separated")
    parser.add_argument("--source", default=None, help="name of the calling system: a header source such as implement or architect, otherwise external (default external)")


@command("inbox add", help="create an inbox note from outside (header with source external by default)",
         configure=_add_args, changes=True)
def inbox_add(ctx, args) -> Outcome:
    if (args.text is None) == (args.file is None):
        raise CommandError("usage", "give exactly one of --text and --file")
    bp = ctx.blueprint
    if args.file is not None:
        source_file = Path(args.file)
        if not source_file.is_absolute():
            source_file = Path(ctx.cwd) / source_file
        if not source_file.is_file():
            raise CommandError("usage", "no such file: %s" % args.file)
        text = read_text_lf(source_file)
    else:
        text = args.text
    areas = [a.strip() for a in args.areas.replace(" ", ",").split(",") if a.strip()]
    path = _wrap(lambda: ops.add_note(bp, text, args.kind, areas, args.source))
    inbox_status.refresh(bp.root)
    rel = bp.rel(path)
    data = result_document("inbox add", [rel], note=refs.ref_object("file:" + rel, rel))
    return Outcome(0, "created %s\nref: file:%s" % (rel, rel), data, [rel])


# --- number ---------------------------------------------------------------------------------------------

@command("inbox number", help="give every new Q? question the next ID from counters.question", changes=True)
def inbox_number(ctx, args) -> Outcome:
    bp = ctx.blueprint
    assigned = _wrap(lambda: ops.number_questions(bp))
    changed = [".amber/amber.json", ".amber/inbox/questions.md"] if assigned else []
    inbox_status.refresh(bp.root)
    data = result_document("inbox number", changed, assigned=assigned)
    text = "numbered %d question(s): %s" % (len(assigned), ", ".join(a["id"] for a in assigned)) if assigned \
        else "no new questions to number"
    return Outcome(0, text, data, changed)


# --- take-requests --------------------------------------------------------------------------------------

@command("inbox take-requests", help="take over request.json (when switched on) and a pending requests.md",
         changes=True)
def inbox_take_requests(ctx, args) -> Outcome:
    bp = ctx.blueprint
    taken = _wrap(lambda: exchange.take_over(bp))
    result = _wrap(lambda: ops.take_requests(bp))
    inbox_status.refresh(bp.root)
    if result["taken"]:
        text = "requests taken over into %s" % result["note"]
    elif result["recreated"]:
        text = "requests.md was missing and has been recreated"
    else:
        text = "requests.md is blank; nothing to take over"
    if taken["answered"]:
        text += "\nanswers taken from request.json: " + ", ".join(taken["answered"])
    if taken["notes"]:
        text += "\nrequests taken from request.json: " + ", ".join(taken["notes"])
    text += "".join("\nnot taken over: %s" % problem["message"] for problem in taken["problems"])
    changed = taken["changed"] + result["changed"]
    data = result_document("inbox take-requests", changed, taken=result["taken"],
                           note=refs.ref_object("file:" + result["note"], result["note"]) if result["note"] else None,
                           recreated=result["recreated"],
                           requestJson={key: taken[key] for key in ("answered", "notes", "problems")})
    return Outcome(0, text, data, changed)


# --- archive --------------------------------------------------------------------------------------------

def _archive_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("files", nargs="*", help="inbox files to move to inbox/archive/<date>/")
    parser.add_argument("--answered-questions", action="store_true",
                        help="move answered and dropped questions out of questions.md")
    parser.add_argument("--accept-gaps", action="store_true",
                        help="your decision as the user: archive a wish although lines of it are not covered")


def _check_wishes(bp, paths: List[Path], accept: bool) -> List[Dict[str, Any]]:
    """The line coverage of every wish among ``paths``; refuses gaps unless the user accepts them (resolve-64)."""
    if not wish_lines.switched_on(bp.config):
        return []
    found = [wish_lines.report(bp, path) for path in paths if wish_lines.is_wish(path)]
    gaps = [item for item in found if not item["complete"]]
    if gaps and not accept:
        raise CommandError("wish-not-covered", "nothing was archived:\n" + "\n".join("- %s: %s" % (
            item["file"].rsplit("/", 1)[-1], wish_lines.gap_text(item)) for item in gaps) +
            "\nsee `sdd-amber audit lines <file>`", "file:" + gaps[0]["file"], exit_code=1)
    return found


def _record_wishes(bp, wishes: List[Dict[str, Any]], moved: List[Dict[str, str]]) -> List[str]:
    if not wishes:
        return []
    targets = {item["from"]: item["to"] for item in moved}
    data = evidence.load(bp.root)
    for wish in wishes:
        data["wishes"][targets[wish["file"]]] = {"requirements": wish["requirements"], "lines": len(wish["lines"]),
                                                  "acceptedLines": wish["gaps"]}
        wish_lines.forget(bp.root, wish["file"].rsplit("/", 1)[-1])
    return [evidence.save(bp.root, data)]


@command("inbox archive", help="move files (and answered questions) to inbox/archive/<date>/",
         configure=_archive_args, changes=True)
def inbox_archive(ctx, args) -> Outcome:
    if not args.files and not args.answered_questions:
        raise CommandError("usage", "give files to archive and/or --answered-questions")
    bp = ctx.blueprint
    paths = _wrap(lambda: [ops.resolve_inbox_file(bp, name, Path(ctx.cwd)) for name in args.files])
    wishes = _check_wishes(bp, paths, args.accept_gaps)
    result = _wrap(lambda: ops.archive(bp, args.files, args.answered_questions, Path(ctx.cwd)))
    result["changed"] += _record_wishes(bp, wishes, result["moved"])
    inbox_status.refresh(bp.root)
    lines = ["%s -> %s" % (m["from"], m["to"]) for m in result["moved"]]
    if result["questions"]:
        lines.append("archived questions: " + ", ".join(result["questions"]))
    changed = list(dict.fromkeys(result["changed"]))
    data = result_document("inbox archive", changed, moved=result["moved"], questions=result["questions"])
    return Outcome(0, "\n".join(lines) or "nothing to archive", data, changed)
