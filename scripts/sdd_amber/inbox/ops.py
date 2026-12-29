"""``inbox answer|add|number|take-requests|archive`` (sections 3.8 and 8.4). All writes are atomic."""
from __future__ import annotations

from sdd_amber.platform import locking

import os
import re
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sdd_amber.blueprint import config as cfg, inbox as inbox_parse
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.blueprint.spec import DASH
from sdd_amber.inbox import status as inbox_status
from sdd_amber.platform.fsio import atomic_write_text, read_text, read_text_lf

KINDS_ADD = ("note", "feature")
TEXT_RESERVED = ("skip", "drop")


class InboxError(Exception):
    """A request that cannot be done; the command turns it into an error document (exit code 1)."""

    def __init__(self, code: str, message: str, ref: Optional[str] = None) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.ref = ref


def today() -> str:
    return date.today().isoformat()


# --- answer -----------------------------------------------------------------------------------------------

class AnswerRequest:
    """One group of ``inbox answer``: a question ID and one answer form (``select``, ``none``, ``text``,
    ``other``, ``skip``, ``drop`` or ``clear``) with its value."""

    FORMS = ("select", "none", "text", "other", "skip", "drop", "clear")

    def __init__(self, question_id: str, form: str, value: Optional[str] = None) -> None:
        self.question_id = question_id
        self.form = form
        self.value = value


def answer_line_value(question: inbox_parse.Question, request: AnswerRequest) -> str:
    """The text after ``Answer:`` for a request; raises :class:`InboxError` for an answer that does not fit."""
    qid, select, form = question.id, question.select, request.form
    ref = "question:" + qid
    if form == "clear":
        return ""
    if form in ("skip", "drop"):
        return form
    if select not in ("one", "many", "text"):
        raise InboxError("question-invalid", "%s has no valid Select; fix questions.md first" % qid, ref)
    if form == "text":
        text = (request.value or "").strip()
        if select != "text":
            raise InboxError("answer-invalid", "%s is Select: %s; --text answers only Select: text questions "
                             "(use --select or --other)" % (qid, select), ref)
        if not text or "\n" in text or "\r" in text:
            raise InboxError("answer-invalid", "%s: the text answer must be one non-empty line" % qid, ref)
        if text.lower() in TEXT_RESERVED:
            raise InboxError("answer-invalid", "%s: a text answer may not be %r (use --%s)" % (qid, text, text.lower()),
                             ref)
        return text
    if select == "text":
        raise InboxError("answer-invalid", "%s is Select: text; answer it with --text" % qid, ref)
    if form == "none":
        if select != "many":
            raise InboxError("answer-invalid", "%s is Select: one; --none answers only Select: many questions" % qid, ref)
        return "none"
    if form == "other":
        text = (request.value or "").strip()
        if not text or "\n" in text or "\r" in text:
            raise InboxError("answer-invalid", "%s: the other answer must be one non-empty line" % qid, ref)
        return "other: " + text
    keys = [part.strip().lower() for part in re.split(r"[,\s]+", request.value or "") if part.strip()]
    valid = [key for key, _ in question.options]
    unknown = [key for key in keys if key not in valid]
    if not keys:
        raise InboxError("answer-invalid", "%s: no option key given" % qid, ref)
    if unknown:
        raise InboxError("answer-invalid", "%s: unknown option key %s (options: %s)" % (
            qid, ", ".join(unknown), ", ".join(valid)), ref)
    if len(set(keys)) != len(keys):
        raise InboxError("answer-invalid", "%s: option key given twice" % qid, ref)
    if select == "one" and len(keys) != 1:
        raise InboxError("answer-invalid", "%s is Select: one; give exactly one key" % qid, ref)
    return ", ".join(keys)


def apply_answers(bp: Blueprint, requests: Sequence[AnswerRequest]) -> List[str]:
    """Validate every request first, then write all answers in one atomic write. Returns the answered IDs."""
    if not requests:
        raise InboxError("usage", "no question given")
    path = inbox_status.questions_path(bp)
    if not path.is_file():
        raise InboxError("unknown-question", "there is no questions.md", "question:" + requests[0].question_id)
    questions = {q.id: q for q in inbox_status.numbered_questions(bp)}
    seen = set()
    edits = []  # type: List[Tuple[inbox_parse.Question, str]]
    for request in requests:
        question = questions.get(request.question_id)
        if question is None:
            raise InboxError("unknown-question", "no question %s in questions.md" % request.question_id,
                             "question:" + request.question_id)
        if question.id in seen:
            raise InboxError("answer-invalid", "%s is answered twice in one call" % question.id,
                             "question:" + question.id)
        seen.add(question.id)
        value = answer_line_value(question, request)
        if value:
            check = inbox_parse.Question(question.id, question.area, question.title, question.line)
            check.select, check.options, check.answer = question.select, question.options, value
            state, _ = inbox_parse.answer_state(check)
            if state not in ("answered", "skipped", "dropped"):
                raise InboxError("answer-invalid", "%s: the answer %r does not match the answer grammar" % (
                    question.id, value), "question:" + question.id)
        edits.append((question, value))
    text, newline = read_text(path)
    lines = text.split("\n")
    # apply from the bottom so insertions do not move lines still to be edited
    for question, value in sorted(edits, key=lambda item: item[0].line, reverse=True):
        new_line = "- Answer: " + value if value else "- Answer:"
        if question.answer_line is not None:
            lines[question.answer_line - 1] = new_line
        else:
            at = question.end_line
            while at > question.line and not lines[at - 1].strip():
                at -= 1
            lines.insert(at, new_line)
    atomic_write_text(path, "\n".join(lines), newline)
    return [question.id for question, _ in edits]


# --- number ---------------------------------------------------------------------------------------------

_UNNUMBERED = re.compile(r"^## Q\? (\[[^\]]*\] .*)$")


def number_questions(bp: Blueprint) -> List[Dict[str, str]]:
    """Replace every ``Q?`` heading by the next free ID from ``counters.question``. Returns ``[{id, title}]``."""
    path = inbox_status.questions_path(bp)
    if not path.is_file():
        return []
    text, newline = read_text(path)
    lines = text.split("\n")
    waiting = [index for index, line in enumerate(lines) if _UNNUMBERED.match(line)]
    if not waiting:
        return []
    config = dict(bp.config)
    counters = dict(config.get("counters")) if isinstance(config.get("counters"), dict) else {}
    counter = counters.get("question")
    counter = counter if isinstance(counter, int) and not isinstance(counter, bool) else 0
    highest = max([q.number for q in inbox_parse.parse_questions_text(text) if q.number is not None] + [0])
    last = max(counter, highest)
    assigned = []  # type: List[Dict[str, str]]
    for index in waiting:
        last += 1
        match = _UNNUMBERED.match(lines[index])
        rest = match.group(1)
        lines[index] = "## Q%d %s" % (last, rest)
        assigned.append({"id": "Q%d" % last, "title": rest.split("] ", 1)[-1].strip()})
    counters["question"] = last
    config["counters"] = counters
    cfg.write_config(bp.root, config)  # first, so a number is never handed out twice
    atomic_write_text(path, "\n".join(lines), newline)
    return assigned


# --- add / take-requests ----------------------------------------------------------------------------------

def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "note"


def _free_note_name(bp: Blueprint, prefix: str, day: str) -> str:
    """``<prefix>-<date>-<n>.md`` not used in the inbox and not yet in today's archive folder."""
    number = 1
    while True:
        name = "%s-%s-%d.md" % (prefix, day, number)
        if not (bp.inbox_dir / name).exists() and not (bp.inbox_dir / "archive" / day / name).exists():
            return name
        number += 1


def _header(source: str, day: str, kind: str, areas: Sequence[str]) -> str:
    return "---\nsource: %s\ndate: %s\nkind: %s\nareas: %s\n---\n" % (source, day, kind, ", ".join(areas))


def _add_note_unlocked(bp: Blueprint, text: str, kind: str = "note", areas: Sequence[str] = (), source: Optional[str] = None
             ) -> Path:
    """Create an inbox note with a correct header. Returns its path."""
    if kind not in KINDS_ADD:
        raise InboxError("usage", "--kind must be note or feature")
    if not text.strip():
        raise InboxError("usage", "the note is empty")
    known = set(bp.specs) | set(bp.area_folders) | set(bp.layer_folders)
    unknown = [a for a in areas if a not in known]
    if unknown:
        raise InboxError("unknown-area", "unknown area or layer: %s" % ", ".join(unknown), "area:" + unknown[0])
    name_in = (source or "external").strip() or "external"
    header_source = name_in if name_in in inbox_parse.SOURCES else "external"
    body = text.replace("\r\n", "\n").rstrip() + "\n"
    if header_source != name_in:
        body = "From: %s\n\n%s" % (name_in.replace("\n", " "), body)
    day = today()
    name = _free_note_name(bp, _slug(name_in), day)
    path = bp.inbox_dir / name
    atomic_write_text(path, _header(header_source, day, kind, list(areas)) + "\n" + body)
    return path


def _trim_blank_lines(text: str) -> str:
    """Remove blank lines at the start and the end; every other character stays as the user wrote it."""
    lines = text.split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n" if lines else ""


def _requests_body(text: str, template: str) -> str:
    """The user's content of a pending ``requests.md``: everything after the template's comment; when the
    comment itself was changed, everything except the title line, so nothing the user wrote is lost."""
    text = text.replace("\r\n", "\n")
    end = text.find("-->")
    if end != -1:
        head = text[:end + 3]
        if inbox_parse.normalise_whitespace(head) == inbox_parse.normalise_whitespace(template):
            return _trim_blank_lines(text[end + 3:])
    lines = text.split("\n")
    if lines and lines[0].strip() == "# Requests":
        lines = lines[1:]
    return _trim_blank_lines("\n".join(lines))


def take_requests(bp: Blueprint) -> Dict[str, Any]:
    """Move a pending ``requests.md`` into ``request-<date>-<n>.md`` and reset it; recreate it when missing."""
    template = read_text_lf(inbox_parse.REQUESTS_TEMPLATE)
    path = bp.inbox_dir / "requests.md"
    result = {"taken": False, "note": None, "recreated": False, "changed": []}  # type: Dict[str, Any]
    if not path.is_file():
        atomic_write_text(path, template)
        result["recreated"] = True
        result["changed"] = [bp.rel(path)]
        return result
    text = read_text_lf(path)
    if not inbox_parse.requests_pending(text):
        return result
    body = _requests_body(text, template)
    changed = []  # type: List[str]
    if body.strip():
        day = today()
        note = bp.inbox_dir / _free_note_name(bp, "request", day)
        atomic_write_text(note, _header("human", day, "note", []) + "\n" + body)  # note first: nothing is lost
        result["taken"] = True
        result["note"] = bp.rel(note)
        changed.append(bp.rel(note))
    atomic_write_text(path, template)
    changed.append(bp.rel(path))
    result["changed"] = changed
    return result


# --- archive ------------------------------------------------------------------------------------------------

def _is_inside(path: Path, folder: Path) -> bool:
    try:
        return os.path.commonpath([os.path.realpath(str(path)), os.path.realpath(str(folder))]) == \
            os.path.realpath(str(folder))
    except ValueError:
        return False


def _resolve_inbox_file(bp: Blueprint, name: str, cwd: Path) -> Path:
    candidates = [Path(name)] if Path(name).is_absolute() else [cwd / name, bp.root / name, bp.inbox_dir / name]
    for candidate in candidates:
        if candidate.is_file() and _is_inside(candidate, bp.inbox_dir):
            found = candidate
            break
    else:
        raise InboxError("inbox-file", "not a file in the inbox: %s" % name, "file:" + name.replace("\\", "/"))
    if _is_inside(found, bp.inbox_dir / "archive"):
        raise InboxError("inbox-file", "%s is already archived" % name)
    if found.name in ("status.json", "request.json", "requests.md"):
        raise InboxError("inbox-file", "%s cannot be archived" % found.name)
    return found


def _free_target(path: Path) -> Path:
    if not path.exists():
        return path
    number = 2
    while True:
        candidate = path.with_name("%s-%d%s" % (path.stem, number, path.suffix))
        if not candidate.exists():
            return candidate
        number += 1


def _remove_answered(bp: Blueprint, day: str) -> Tuple[List[str], List[str]]:
    """Move answered and dropped questions to ``archive/<date>/questions.md``; remove ``questions.md`` when
    no question is left. Returns ``(question IDs, changed paths)``."""
    path = inbox_status.questions_path(bp)
    if not path.is_file():
        return [], []
    text, newline = read_text(path)
    questions = inbox_parse.parse_questions_text(text)
    lines = text.split("\n")
    done = [q for q in questions if q.number is not None and inbox_parse.answer_state(q)[0] in ("answered", "dropped")]
    if not done:
        return [], []
    blocks = []  # type: List[str]
    drop = set()
    for question in done:
        blocks.append("\n".join(lines[question.line - 1:question.end_line]).rstrip("\n"))
        drop.update(range(question.line - 1, question.end_line))
    remaining = [line for index, line in enumerate(lines) if index not in drop]
    left = [q for q in questions if q not in done]
    folder = bp.inbox_dir / "archive" / day
    target = folder / "questions.md"
    header_end = questions[0].line - 1 if questions else 0
    archived_text = ("\n".join(lines[:header_end]).rstrip("\n") + "\n\n" if header_end else "") if not target.exists() else ""
    previous = read_text_lf(target).rstrip("\n") + "\n\n" if target.exists() else ""
    atomic_write_text(target, previous + archived_text + "\n\n".join(blocks) + "\n")
    changed = [bp.rel(target)]
    if left:
        atomic_write_text(path, "\n".join(remaining), newline)
    else:
        os.remove(str(path))
    changed.append(bp.rel(path))
    return [q.id for q in done], changed


def archive(bp: Blueprint, files: Sequence[str], answered_questions: bool, cwd: Path) -> Dict[str, Any]:
    """Move files to ``inbox/archive/<date>/`` and (optionally) answered questions out of ``questions.md``."""
    day = today()
    folder = bp.inbox_dir / "archive" / day
    sources = [_resolve_inbox_file(bp, name, cwd) for name in files]
    questions_file = inbox_status.questions_path(bp)
    moved = []  # type: List[Dict[str, str]]
    changed = []  # type: List[str]
    for source in sources:
        if source == questions_file or source.name == "questions.md":
            if inbox_status.numbered_questions(bp):
                raise InboxError("inbox-file", "questions.md still has questions; use --answered-questions", 
                                 "file:" + bp.rel(source))
    for source in sources:
        target = _free_target(folder / source.name)
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(str(source), str(target))
        moved.append({"from": bp.rel(source), "to": bp.rel(target)})
        changed += [bp.rel(source), bp.rel(target)]
    question_ids = []  # type: List[str]
    if answered_questions:
        question_ids, extra = _remove_answered(bp, day)
        changed += extra
    return {"moved": moved, "questions": question_ids, "changed": changed}


def add_note(bp: Blueprint, text: str, kind: str = "note", areas: Sequence[str] = (), source: Optional[str] = None
             ) -> Path:
    """Create an inbox note under the blueprint write lock (the file name number is taken safely, D00119)."""
    with locking.hold(bp.root):
        return _add_note_unlocked(bp, text, kind, areas, source)
