"""``inbox/request.json``: questions, answers and new wishes for other systems (resolve-57 to resolve-61, D00135).

``questions.md`` stays the source. This file is rewritten from it, but answers and wishes that another system wrote
into the file and nobody took over yet are carried along.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber.blueprint import inbox as inbox_parse
from sdd_amber.blueprint.ignore import ensure_ignored
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import jsonio
from sdd_amber.platform import locking
from sdd_amber.platform.fsio import atomic_write_text

NAME = "request.json"
TYPES = {"one": "single-choice", "many": "multiple-choice", "text": "text"}
ACCEPTS = {"one": ["keys", "other", "skip", "drop"], "many": ["keys", "none", "other", "skip", "drop"],
           "text": ["text", "skip", "drop"]}
FLAGS = ("none", "skip", "drop")
CLOSED = ("answered", "dropped")   # an answer that stands in questions.md is not replaced


def is_enabled(bp: Blueprint) -> bool:
    settings = bp.config.get("inbox")
    return isinstance(settings, dict) and settings.get("requestJson") is True


def request_path(bp: Blueprint) -> Path:
    return bp.inbox_dir / NAME


def _load(path: Path) -> Tuple[Optional[Dict[str, Any]], bool]:
    """``(document or None, readable)``; a missing file is readable."""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return None, True
    except (OSError, ValueError):
        return None, False
    return (data, True) if isinstance(data, dict) else (None, False)


def _entries(document: Optional[Dict[str, Any]], key: str) -> List[Any]:
    value = (document or {}).get(key)
    return value if isinstance(value, list) else []


def _given_answers(document: Optional[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """The entries of the file that carry an answer, by question ID."""
    return {str(entry.get("id")): entry for entry in _entries(document, "questions")
            if isinstance(entry, dict) and entry.get("answer") is not None}


def _stored_answer(state: str, parsed: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The answer of ``questions.md`` in the form another system writes it."""
    if state in ("skipped", "dropped"):
        return {"skip" if state == "skipped" else "drop": True}
    if state != "answered" or not parsed:
        return None
    return {"none": True} if parsed.get("keys") == [] else dict(parsed)


def _question(question: inbox_parse.Question, suggested: List[str], given: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    state, parsed = inbox_parse.answer_state(question)
    select = question.select if question.select in TYPES else "text"
    answer, error = _stored_answer(state, parsed), None
    if given is not None and state not in CLOSED and given["answer"] != answer:
        answer, error = given["answer"], given.get("error")
        state = "invalid" if error else "submitted"
    return {"id": question.id, "area": question.area, "type": TYPES[select], "title": question.title,
            "context": question.context or None,
            "options": [{"key": key, "label": label, "suggested": key in suggested} for key, label in question.options],
            "accepts": ACCEPTS[select], "answer": answer, "answerState": state, "error": error}


def waiting(bp: Blueprint) -> Tuple[bool, List[str]]:
    """``(new requests, question IDs with a new answer)`` of the file; entries refused with an error do not count."""
    if not is_enabled(bp):
        return False, []
    document, _ = _load(request_path(bp))
    requests = any(not (isinstance(entry, dict) and entry.get("error")) for entry in _entries(document, "requests"))
    given = _given_answers(document)
    return requests, [q.id for q in bp.questions() if q.number is not None and q.id in given
                      and _question(q, [], given[q.id])["answerState"] == "submitted"]


def build_document(bp: Blueprint, previous: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    from sdd_amber.inbox import status as inbox_status
    given = _given_answers(previous)
    questions = [_question(q, inbox_status.suggested_keys(q), given.get(q.id))
                 for q in inbox_status.numbered_questions(bp)]
    return jsonio.document("request", {"generatedAt": jsonio.now_iso(), "questions": questions,
                                       "requests": _entries(previous, "requests")})


def write(bp: Blueprint) -> bool:
    """Rewrite the file when its content changed. A file that is not valid JSON is left alone: it may hold answers."""
    if not is_enabled(bp):
        return False
    with locking.hold(bp.root, timeout=10):
        previous, readable = _load(request_path(bp))
        if not readable:
            return False
        document = build_document(bp, previous)
        if previous is not None and dict(previous, generatedAt=None) == dict(document, generatedAt=None):
            return False
        ensure_ignored(bp.root, "inbox/" + NAME)
        atomic_write_text(request_path(bp), jsonio.dumps(document))
        return True


# --- take-over --------------------------------------------------------------------------------------------

def answer_request(question_id: str, answer: Any) -> Any:
    """The ``inbox answer`` form of one answer object; raises ``InboxError`` when it has another shape."""
    from sdd_amber.inbox import ops
    problem = ops.InboxError("answer-invalid", "%s: the answer must be an object with exactly one of keys, none, text, "
                             "other, skip and drop" % question_id, "question:" + question_id)
    if not isinstance(answer, dict) or len(answer) != 1:
        raise problem
    form, value = next(iter(answer.items()))
    if form in FLAGS and value is True:
        return ops.AnswerRequest(question_id, form)
    if form in ("text", "other") and isinstance(value, str):
        return ops.AnswerRequest(question_id, form, value)
    if form == "keys" and isinstance(value, list) and all(isinstance(key, str) for key in value):
        return ops.AnswerRequest(question_id, "select" if value else "none", ",".join(value))
    raise problem


def _take_answers(bp: Blueprint, given: Dict[str, Dict[str, Any]], problems: List[Dict[str, str]]) -> List[str]:
    from sdd_amber.inbox import ops, status as inbox_status
    questions = {q.id: q for q in inbox_status.numbered_questions(bp)}
    valid = []
    for question_id, entry in given.items():
        entry.pop("error", None)
        question = questions.get(question_id)
        if question is None:
            problems.append({"ref": "question:" + question_id, "message": "no question %s in questions.md" % question_id})
            continue
        state, parsed = inbox_parse.answer_state(question)
        if state in CLOSED or entry["answer"] == _stored_answer(state, parsed):
            continue
        try:
            request = answer_request(question_id, entry["answer"])
            ops.answer_line_value(question, request)
            valid.append(request)
        except ops.InboxError as exc:
            entry["error"] = exc.message
            problems.append({"ref": "question:" + question_id, "message": exc.message})
    return ops.apply_answers(bp, valid) if valid else []


def _take_wishes(bp: Blueprint, wishes: List[Any], problems: List[Dict[str, str]]) -> Tuple[List[str], List[Any]]:
    """Every wish becomes a note; returns ``(notes, wishes that stay in the file)``."""
    from sdd_amber.inbox import ops
    notes, left = [], []  # type: Tuple[List[str], List[Any]]
    for number, wish in enumerate(wishes, 1):
        text = wish.get("text") if isinstance(wish, dict) else None
        areas = (wish.get("areas") or []) if isinstance(wish, dict) else []
        try:
            if not isinstance(text, str) or not isinstance(areas, list) or not all(isinstance(a, str) for a in areas):
                raise ops.InboxError("request-invalid", "a request needs a text and may have a list of areas")
            notes.append(bp.rel(ops.add_note(bp, text, "note", areas, "human")))
        except ops.InboxError as exc:
            problems.append({"ref": "request:%d" % number, "message": exc.message})
            left.append(dict(wish, error=exc.message) if isinstance(wish, dict) else {"text": str(wish),
                                                                                       "error": exc.message})
    return notes, left


def take_over(bp: Blueprint) -> Dict[str, Any]:
    """Transfer valid answers to ``questions.md`` and wishes into notes; what is invalid stays with its error."""
    result = {"answered": [], "notes": [], "problems": [], "changed": []}  # type: Dict[str, Any]
    if not is_enabled(bp):
        return result
    path = request_path(bp)
    with locking.hold(bp.root):
        document, readable = _load(path)
        if not readable:
            result["problems"].append({"ref": "file:" + bp.rel(path), "message": "request.json is not valid JSON; "
                                       "nothing was taken over"})
        if document is None:
            return result
        result["answered"] = _take_answers(bp, _given_answers(document), result["problems"])
        result["notes"], document["requests"] = _take_wishes(bp, _entries(document, "requests"), result["problems"])
        atomic_write_text(path, jsonio.dumps(document))   # the errors; write() then rebuilds the file
        write(Blueprint(bp.root))
    if result["answered"]:
        result["changed"].append(".amber/inbox/questions.md")
    result["changed"] += result["notes"]
    return result
