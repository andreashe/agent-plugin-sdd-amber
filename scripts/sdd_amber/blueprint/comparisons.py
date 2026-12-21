"""Architecture comparison folders ``layers/tech/comparisons/A<nnnnn>/`` (parse only).

``arch new|metrics|score|record`` (:mod:`sdd_amber.arch`) write these folders; ``result.md`` starts with a
``- Winner: <letter>`` line (``none`` when there is no winner) and a ``- Decision: D<nnnnn>`` line.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

from sdd_amber.platform.fsio import read_text_lf

COMPARISON_DIR_RE = re.compile(r"^A\d{5,}$")


class Comparison:
    def __init__(self, comparison_id: str, path: Path) -> None:
        self.id = comparison_id
        self.path = path
        self.has_result = (path / "result.md").is_file()
        self.winner = None     # type: Optional[str]
        self.decision = None   # type: Optional[str]
        if self.has_result:
            text = read_text_lf(path / "result.md")
            winner = re.search(r"(?im)^[-*\s]*\**winner\**:\s*\**\s*([A-Za-z0-9-]+)", text)
            if winner and winner.group(1).lower() not in ("none", "-", "tie"):
                self.winner = winner.group(1)
            decision = re.search(r"(?im)^[-*\s]*\**decision\**:.*?(D\d{5,})", text)
            if decision:
                self.decision = decision.group(1)


def list_comparisons(layers_dir: Path) -> List[Comparison]:
    base = Path(layers_dir) / "tech" / "comparisons"
    found = []
    if base.is_dir():
        for child in sorted(base.iterdir()):
            if child.is_dir() and COMPARISON_DIR_RE.match(child.name):
                found.append(Comparison(child.name, child))
    return found
