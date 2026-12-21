"""Migration steps: one function per format version (section 5.8, 3.13).

Format version 1 is the first version, so the production table is empty. A step is registered for the version it
migrates *to* (``register_step(2, fn)`` migrates a version-1 blueprint to version 2) and receives a
:class:`StepContext`: it changes files only through ``ctx.write`` (which skips the write in a dry run, so ``--dry-run``
can list the changes), and reports anything ambiguous with ``ctx.note`` instead of guessing.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, List

from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

STEPS = {}  # type: Dict[int, Callable[["StepContext"], None]]


class StepContext:
    def __init__(self, root: Path, dry_run: bool) -> None:
        self.root = Path(root)
        self.amber = self.root / ".amber"
        self.dry_run = dry_run
        self.changes = []  # type: List[str]     # human-readable list of what the step did or would do
        self.paths = []    # type: List[str]     # project-relative paths of changed files
        self.notes = []    # type: List[str]     # ambiguities for inbox/migrate-<date>.md

    def read(self, rel: str) -> str:
        return read_text_lf(self.root / rel)

    def write(self, rel: str, text: str, description: str) -> None:
        """Write a project file (not in a dry run) and record the change."""
        self.changes.append(description)
        if rel not in self.paths:
            self.paths.append(rel)
        if not self.dry_run:
            atomic_write_text(self.root / rel, text)

    def note(self, text: str) -> None:
        self.notes.append(text)


def register_step(version: int, function: Callable[[StepContext], None]) -> None:
    """Register the step that migrates a blueprint *to* ``version``."""
    STEPS[version] = function


def unregister_step(version: int) -> None:
    STEPS.pop(version, None)
