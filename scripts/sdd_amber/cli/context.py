"""The per-run context handed to every command."""
from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.cli.registry import CommandError


class Context:
    """``cwd`` where the program was started, ``root`` the blueprint root (``None`` without a blueprint),
    ``json`` whether ``--json`` was given, ``skill`` the skill the call is made for (for the change log)."""

    def __init__(self, cwd: Path, root: Optional[Path], json_mode: bool, skill: Optional[str]) -> None:
        self.cwd = cwd
        self.root = root
        self.json = json_mode
        self.skill = skill
        self._blueprint = None  # type: Optional[Blueprint]

    @property
    def blueprint(self) -> Blueprint:
        """The loaded :class:`Blueprint`; raises ``CommandError`` (exit 2) when there is none."""
        if self.root is None:
            raise CommandError("no-blueprint", "no blueprint found: there is no .amber/amber.json in %s or above "
                               "(run /sdd-amber:init)" % self.cwd)
        if self._blueprint is None:
            self._blueprint = Blueprint(self.root)
        return self._blueprint

    def fresh_blueprint(self) -> Blueprint:
        """A newly loaded blueprint (after files were changed)."""
        if self.root is None:
            raise CommandError("no-blueprint", "no blueprint found")
        self._blueprint = Blueprint(self.root)
        return self._blueprint
