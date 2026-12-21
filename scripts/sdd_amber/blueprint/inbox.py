"""Inbox parsing: file headers, ``questions.md``, ``requests.md`` state and the answer grammar (section 3.8).

Parse only. Answering, numbering, taking requests, archiving and the ``inbox/status.json`` document are built on
these parsers in ``sdd_amber.inbox``.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sdd_amber import PLUGIN_ROOT
from sdd_amber.platform.fsio import read_text_lf

SOURCES = ("human", "extract", "review", "rebuild", "presets", "migrate", "resolve", "hook", "implement", "architect", "external")
KINDS = ("note", "feature", "finding", "question", "report")
HEADER_KEYS = ("source", "date", "kind", "areas")
SELECT_VALUES = ("one", "many", "text")
QUESTION_HEADING = re.compile(r"^## (Q\d+|Q\?) \[([^\]]*)\] (.*)$")
OPTION_RE = re.compile(r"^  - ([^:\s]+): ?(.*)$")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

REQUESTS_TEMPLATE = PLUGIN_ROOT / "templates" / "blueprint" / "inbox" / "requests.md"


def parse_header(text: str) -> Tuple[Optional[Dict[str, str]], List[str], int]:
    """Parse the ``---`` header of an inbox file.

    Returns ``(header or None, problems, index of the first body line)``. ``None`` without problems means
    the file has no header (a human note). A header that is opened but malformed returns problems.
    """
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, [], 0
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return None, ["header is not closed with '---'"], 0
    header = {}  # type: Dict[str, str]
    problems = []
    for line in lines[1:end]:
        match = re.match(r"^([a-z]+):\s*(.*)$", line)
        if not match:
            if line.strip():
                problems.append("unreadable header line: %r" % line)
            continue
        header[match.group(1)] = match.group(2).strip()
    for key in HEADER_KEYS:
        if key not in header:
            problems.append("header key missing: %s" % key)
    if header.get("source") and header["source"] not in SOURCES:
        problems.append("invalid source %r" % header["source"])
    if header.get("kind") and header["kind"] not in KINDS:
        problems.append("invalid kind %r" % header["kind"])
    if header.get("date") and not ISO_DATE.match(header["date"]):
        problems.append("invalid date %r" % header["date"])
    return header, problems, end + 1


class Question:
    """A parsed question of ``questions.md``. ``problems`` are ``(code, message)``."""

    def __init__(self, qid: str, area: str, title: str, line: int) -> None:
        self.id = qid
        self.area = area
        self.title = title
        self.line = line
        self.select = None            # type: Optional[str]
        self.context = ""
        self.evidence = ""
        self.options = []             # type: List[Tuple[str, str]]
        self.has_options_field = False
        self.suggested = ""
        self.answer = None            # type: Optional[str]
        self.answer_line = None       # type: Optional[int]   1-based line of the ``- Answer:`` line
        self.end_line = line          # 1-based last line of the question block
        self.problems = []            # type: List[Tuple[str, str]]

    @property
    def number(self) -> Optional[int]:
        return int(self.id[1:]) if re.match(r"^Q\d+$", self.id) else None


def parse_questions_text(text: str) -> List[Question]:
    lines = text.split("\n")
    questions = []  # type: List[Question]
    current = None  # type: Optional[Question]
    in_options = False
    for index, line in enumerate(lines):
        heading = QUESTION_HEADING.match(line)
        if heading:
            current = Question(heading.group(1), heading.group(2), heading.group(3).strip(), index + 1)
            questions.append(current)
            in_options = False
            continue
        if line.startswith("## "):
            current = None
            continue
        if current is None:
            continue
        option = OPTION_RE.match(line)
        if in_options and option:
            current.options.append((option.group(1), option.group(2).strip()))
            continue
        field = re.match(r"^- ([A-Za-z]+):\s?(.*)$", line)
        if field:
            name, value = field.group(1), field.group(2).strip()
            in_options = name == "Options"
            if name == "Select":
                current.select = value
            elif name == "Context":
                current.context = value
            elif name == "Evidence":
                current.evidence = value
            elif name == "Options":
                current.has_options_field = True
            elif name == "Suggested":
                current.suggested = value
            elif name == "Answer":
                current.answer = value
                current.answer_line = index + 1
    for position, question in enumerate(questions):
        following = questions[position + 1].line - 1 if position + 1 < len(questions) else len(lines)
        question.end_line = following
        # the block ends before the next '## ' heading of any kind
        for index in range(question.line, following):
            if lines[index].startswith("## "):
                question.end_line = index
                break
    for question in questions:
        _check_question(question)
    return questions


def _check_question(question: Question) -> None:
    if question.select is None:
        question.problems.append(("question-select", "%s has no Select" % question.id))
    elif question.select not in SELECT_VALUES:
        question.problems.append(("question-select", "%s: Select must be one, many or text, found %r" % (
            question.id, question.select)))
    if question.select == "text" and (question.options or question.has_options_field):
        question.problems.append(("question-options", "%s: Select: text must not have options" % question.id))
    if question.select in ("one", "many"):
        if not question.options:
            question.problems.append(("question-options", "%s: no options" % question.id))
        letters = "abcdefghijklmnopqrstuvwxyz"
        if len(question.options) > 26:
            question.problems.append(("question-options", "%s: more than 26 options" % question.id))
        for position, (key, _) in enumerate(question.options):
            if position >= 26 or key != letters[position]:
                question.problems.append(("question-options", "%s: option key %r is not %r" % (
                    question.id, key, letters[position] if position < 26 else "a-z")))
                break
    if question.answer is None:
        question.problems.append(("question-answer-line", "%s has no Answer line" % question.id))


def parse_questions(path: Path) -> List[Question]:
    return parse_questions_text(read_text_lf(path))


def answer_state(question: Question) -> Tuple[str, Optional[Dict[str, object]]]:
    """Apply the answer grammar (section 3.8): ``(state, parsed)``.

    ``state`` is ``unanswered``, ``answered``, ``invalid``, ``skipped`` or ``dropped``; ``parsed`` is
    ``{"keys": [...]}``, ``{"text": ...}``, ``{"other": ...}`` or ``None``.
    """
    raw = (question.answer or "").strip()
    if not raw:
        return "unanswered", None
    low = raw.lower()
    if low == "skip":
        return "skipped", None
    if low == "drop":
        return "dropped", None
    if question.select == "text":
        return "answered", {"text": raw}
    if question.select not in ("one", "many"):
        return "invalid", None
    if low.startswith("other:"):
        other = raw[6:].strip()
        return ("answered", {"other": other}) if other else ("invalid", None)
    valid = [key for key, _ in question.options]
    if question.select == "many" and low == "none":
        return "answered", {"keys": []}
    keys = [part.strip().lower() for part in raw.split(",")]
    if not keys or any(key not in valid for key in keys) or len(set(keys)) != len(keys):
        return "invalid", None
    if question.select == "one" and len(keys) != 1:
        return "invalid", None
    return "answered", {"keys": keys}


def normalise_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def requests_pending(text: str) -> bool:
    """``requests.md`` is pending when its content differs from the template after whitespace normalisation."""
    template = read_text_lf(REQUESTS_TEMPLATE)
    return normalise_whitespace(text) != normalise_whitespace(template)
