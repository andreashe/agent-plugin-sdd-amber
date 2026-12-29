"""The inbox state and the ``inbox/status.json`` document (section 3.8.1)."""
from __future__ import annotations

import datetime
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from sdd_amber.blueprint import inbox as inbox_parse
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.inbox import exchange
from sdd_amber.machine import jsonio
from sdd_amber.platform import locking
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

ITEM_SOURCES = inbox_parse.SOURCES
_EVIDENCE_LINE = re.compile(r"^(.*?):(\d+)(?:-\d+)?(?:\s*\(.*\))?$")


def status_path(bp: Blueprint) -> Path:
    return bp.inbox_dir / "status.json"


def questions_path(bp: Blueprint) -> Path:
    return bp.inbox_dir / "questions.md"


def numbered_questions(bp: Blueprint) -> List[inbox_parse.Question]:
    """Questions with a final ID (``Q<n>``); questions still waiting for their number are left out."""
    return [q for q in bp.questions() if q.number is not None]


def requests_is_pending(bp: Blueprint) -> bool:
    path = bp.inbox_dir / "requests.md"
    return path.is_file() and inbox_parse.requests_pending(read_text_lf(path))


def _stray_questions_file(bp: Blueprint) -> bool:
    """``questions.md`` exists but holds no numbered question: ``resolve`` should archive it."""
    return questions_path(bp).is_file() and not numbered_questions(bp)


def summary(bp: Blueprint) -> Dict[str, Any]:
    """State and counts of the inbox in the order of section 3.8.1."""
    counts = {"unanswered": 0, "answered": 0, "invalid": 0, "skipped": 0, "dropped": 0}
    for question in numbered_questions(bp):
        state, _ = inbox_parse.answer_state(question)
        counts[state] += 1
    pending = requests_is_pending(bp)
    items = len(bp.inbox_files())
    if counts["unanswered"] or counts["invalid"]:
        state = "needs-user"
    elif counts["answered"] or counts["dropped"] or items or pending or _stray_questions_file(bp):
        state = "needs-resolve"
    elif counts["skipped"]:
        state = "idle"
    else:
        state = "empty"
    return {"state": state, "questionsUnanswered": counts["unanswered"], "questionsAnswered": counts["answered"],
            "questionsInvalid": counts["invalid"], "questionsSkipped": counts["skipped"],
            "itemsUnprocessed": items, "requestsPending": bool(pending)}


def waiting(bp: Blueprint) -> Dict[str, List[str]]:
    """What ``implement`` lets ``resolve`` settle first: files with new wishes and IDs of answered questions.

    Findings of other skills and wishes that an unanswered question refers to are left out (implement-37)."""
    submitted, answers = exchange.waiting(bp)
    asked = set()
    for question in numbered_questions(bp):
        state, _ = inbox_parse.answer_state(question)
        if state in ("answered", "dropped"):
            answers.append(question.id)
        elif question.id not in answers:
            asked |= {place["path"] for place in _evidence(bp, question.evidence)}
    wishes = [bp.rel(bp.inbox_dir / "requests.md")] if requests_is_pending(bp) else []
    wishes += [bp.rel(exchange.request_path(bp))] if submitted else []
    wishes += [item["path"] for item in item_objects(bp) if item["source"] in ("human", "external")
               and item["kind"] in ("note", "feature") and item["path"] not in asked]
    return {"wishes": wishes, "answers": sorted(set(answers), key=lambda q: int(q[1:]))}


def exit_code_of(state: str) -> int:
    """Exit codes of ``inbox status``: 0 empty or idle, 10 needs-user, 11 needs-resolve."""
    return {"needs-user": 10, "needs-resolve": 11}.get(state, 0)


def next_action(state: str) -> Dict[str, Any]:
    if state == "needs-user":
        return {"who": "user", "what": "answer-questions", "command": "/sdd-amber:resolve",
                "hint": "Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve."}
    if state == "needs-resolve":
        return {"who": "user", "what": "run-resolve", "command": "/sdd-amber:resolve",
                "hint": "The inbox has items to process: run /sdd-amber:resolve."}
    return {"who": "none", "what": "none", "command": None, "hint": None}


def _evidence(bp: Blueprint, text: str) -> List[Dict[str, Any]]:
    result = []  # type: List[Dict[str, Any]]
    for token in text.split(";"):
        token = token.strip()
        if not token or token.lower() == "none" or token == "\u2014":
            continue
        anchor = None
        if "#" in token:
            token, anchor = [part.strip() for part in token.split("#", 1)]
        line = None
        found = _EVIDENCE_LINE.match(token)
        if found:
            token, line = found.group(1).strip(), int(found.group(2))
        token = re.sub(r"\s*\(.*\)$", "", token).strip()
        if not token or not re.search(r"[./]", token) or " " in token:
            continue  # not a path (for example "session 2026-03-10")
        path = token.replace("\\", "/")
        if "/" not in path and (bp.inbox_dir / path).is_file():
            path = ".amber/inbox/" + path
        item = {"path": path}  # type: Dict[str, Any]
        if line is not None:
            item["line"] = line
        if anchor:
            item["anchor"] = anchor
        result.append(item)
    return result


def suggested_keys(question: inbox_parse.Question) -> List[str]:
    keys = {key for key, _ in question.options}
    found = [part.strip().lower() for part in re.split(r"[,\s]+", question.suggested) if part.strip()]
    return [key for key in found if key in keys]


def question_object(bp: Blueprint, question: inbox_parse.Question) -> Dict[str, Any]:
    """One question as in ``inbox/status.json``."""
    state, parsed = inbox_parse.answer_state(question)
    answer = None  # type: Any
    if state == "answered" and parsed is not None:
        answer = parsed
    elif state == "skipped":
        answer = "skip"
    elif state == "dropped":
        answer = "drop"
    select = question.select if question.select in inbox_parse.SELECT_VALUES else "text"
    placeholder = "--text" if select == "text" else "--select"
    value = "<text>" if select == "text" else "<keys>"
    return {
        "id": question.id, "area": question.area, "title": question.title, "select": select,
        "options": [{"key": key, "label": label} for key, label in question.options],
        "suggested": suggested_keys(question), "answer": answer, "answerState": state,
        "context": question.context or None, "evidence": _evidence(bp, question.evidence),
        "source": {"path": bp.rel(questions_path(bp)), "line": question.line, "anchor": question.id},
        "answerCommand": ["sdd-amber", "inbox", "answer", question.id, placeholder, value]}


def _file_date(path: Path) -> str:
    return datetime.date.fromtimestamp(path.stat().st_mtime).isoformat()


def item_objects(bp: Blueprint) -> List[Dict[str, Any]]:
    items = []  # type: List[Dict[str, Any]]
    for path in bp.inbox_files():
        header, problems, _ = inbox_parse.parse_header(read_text_lf(path))
        header = header or {}
        source = header.get("source") if header.get("source") in ITEM_SOURCES else "human"
        kind = header.get("kind") if header.get("kind") in inbox_parse.KINDS else "note"
        # "a, b" and the YAML list form "[a, b]" both name areas
        areas = [a.strip().strip("'\"") for a in header.get("areas", "").strip().strip("[]").split(",") if a.strip()]
        date = header.get("date") if inbox_parse.ISO_DATE.match(header.get("date", "")) else _file_date(path)
        items.append({"path": bp.rel(path), "source": source, "kind": kind, "areas": areas, "date": date,
                      "processed": False})
    return items


def build_document(bp: Blueprint) -> Dict[str, Any]:
    info = summary(bp)
    return jsonio.document("inbox-status", {
        "generatedAt": jsonio.now_iso(),
        "blueprintRoot": str(bp.root),
        "state": info["state"],
        "counts": {"questionsUnanswered": info["questionsUnanswered"], "questionsAnswered": info["questionsAnswered"],
                   "questionsInvalid": info["questionsInvalid"], "questionsSkipped": info["questionsSkipped"],
                   "itemsUnprocessed": info["itemsUnprocessed"], "requestsPending": info["requestsPending"]},
        "nextAction": next_action(info["state"]),
        "questions": [question_object(bp, q) for q in numbered_questions(bp)],
        "items": item_objects(bp)})


def write_document(bp: Blueprint) -> Tuple[Path, Dict[str, Any]]:
    """Compute the document live and write ``inbox/status.json`` atomically (a fresh read of the files);
    ``inbox/request.json`` follows when it is switched on (resolve-57)."""
    fresh = Blueprint(bp.root)
    document = build_document(fresh)
    path = status_path(fresh)
    atomic_write_text(path, jsonio.dumps(document))
    try:
        exchange.write(fresh)
    except (OSError, locking.LockTimeout):  # a view; the next change writes it again
        pass
    return path, document


def refresh(root: Path) -> None:
    """Rewrite ``inbox/status.json`` after a change; never fails the calling command."""
    try:
        with locking.hold(root, timeout=10):
            write_document(Blueprint(root))
    except (OSError, locking.LockTimeout):  # a view; the next change writes it again
        pass
