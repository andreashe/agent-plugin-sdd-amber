"""Checks that an event never repeats the user's own wording, and numbered source lines (sections 3.14, 8.4).

A text *reuses* the source when, after normalisation (lower case, punctuation and spacing ignored), it equals
one source line, or when it shares a run of ``RUN_WORDS`` or more consecutive words with the source. Text in
backticks is a literal value the user gave (a number, a name, a format, a command): it is ignored for the run
check and breaks a run.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Set, Tuple

from sdd_amber.platform.fsio import read_text_lf

RUN_WORDS = 8
_WORD = re.compile(r"[^\W_]+(?:['\u2019][^\W_]+)?", re.UNICODE)
_LITERAL = re.compile(r"`[^`\n]*`")


class Source:
    """A source note used only for checks and line references; ``label`` names it in messages."""

    def __init__(self, label: str, lines: List[str]) -> None:
        self.label = label
        self.lines = lines
        self.path = None  # type: Optional[Path]

    @classmethod
    def from_file(cls, path: Path, label: Optional[str] = None) -> "Source":
        source = cls(label or Path(path).name, split_lines(read_text_lf(path)))
        source.path = Path(path)
        return source

    def numbered(self) -> str:
        return "".join("%d: %s\n" % (number, line) for number, line in enumerate(self.lines, 1))


def split_lines(text: str) -> List[str]:
    """Lines of a text; a final line break does not start another line."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def words(text: str) -> List[str]:
    """Normalised words of ``text``; backticks themselves are dropped, their content stays."""
    return [match.lower() for match in _WORD.findall(text.replace("`", " "))]


def _runs(text: str) -> List[List[str]]:
    """Word sequences of ``text`` between literal (backticked) spans."""
    return [words(part) for part in _LITERAL.split(text)]


def _grams(sequence: Sequence[str], size: int) -> Iterable[Tuple[str, ...]]:
    for index in range(len(sequence) - size + 1):
        yield tuple(sequence[index:index + size])


def reuse(text: str, sources: Sequence[Source]) -> Optional[str]:
    """Why ``text`` copies the user's wording, or ``None`` when it does not."""
    mine = words(text)
    if not mine:
        return None
    for source in sources:
        for number, line in enumerate(source.lines, 1):
            if words(line) == mine:
                return "equals line %d of %s" % (number, source.label)
    grams = set()  # type: Set[Tuple[str, ...]]
    for source in sources:
        grams.update(_grams(words("\n".join(source.lines)), RUN_WORDS))
    for run in _runs(text):
        for gram in _grams(run, RUN_WORDS):
            if gram in grams:
                return "shares a run of %d or more consecutive words with the source: \"%s\"" % (
                    RUN_WORDS, " ".join(gram))
    return None


def check_lines(source: Source, lines: Sequence[int]) -> Optional[str]:
    """Message when a requirement names a line the source does not have."""
    bad = [number for number in lines if number < 1 or number > len(source.lines)]
    if bad:
        return "%s has %d line(s); no line %s" % (source.label, len(source.lines), ", ".join(map(str, bad)))
    return None
