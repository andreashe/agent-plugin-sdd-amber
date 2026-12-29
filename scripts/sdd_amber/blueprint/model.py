"""The :class:`Blueprint`: everything under ``.amber/`` loaded lazily and cached for one command run."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber.blueprint import audit, comparisons, config as cfg, decisions, inbox, overview, spec
from sdd_amber.platform.fsio import read_text_lf


class Blueprint:
    """A blueprint rooted at ``root`` (the directory that contains ``.amber/``)."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.amber = self.root / ".amber"
        self.behavior_dir = self.amber / "behavior"
        self.layers_dir = self.amber / "layers"
        self._config = None       # type: Optional[Tuple[Optional[Dict[str, Any]], Optional[Tuple[str, str]]]]
        self._specs = None        # type: Optional[Dict[str, spec.Spec]]
        self._decisions = None    # type: Optional[List[decisions.Decision]]
        self._events = None       # type: Optional[List[audit.Event]]
        self._overview = None     # type: Optional[overview.Overview]
        self._comparisons = None  # type: Optional[List[comparisons.Comparison]]

    # -- paths -------------------------------------------------------------------------------------
    def rel(self, path: Path) -> str:
        """Path relative to the blueprint root with forward slashes."""
        return os.path.relpath(str(path), str(self.root)).replace(os.sep, "/")

    # -- config ------------------------------------------------------------------------------------
    def _load_config(self):
        if self._config is None:
            self._config = cfg.read_config(self.root)
        return self._config

    @property
    def config(self) -> Dict[str, Any]:
        """The parsed ``amber.json`` (an empty dict when it is missing or broken; see :attr:`config_error`)."""
        return self._load_config()[0] or {}

    @property
    def config_error(self) -> Optional[Tuple[str, str]]:
        return self._load_config()[1]

    @property
    def layer_ids(self) -> List[str]:
        layers = self.config.get("layers")
        return [str(item) for item in layers] if isinstance(layers, list) else []

    # -- folders -----------------------------------------------------------------------------------
    @property
    def area_folders(self) -> List[str]:
        if not self.behavior_dir.is_dir():
            return []
        return sorted(p.name for p in self.behavior_dir.iterdir() if p.is_dir())

    @property
    def layer_folders(self) -> List[str]:
        if not self.layers_dir.is_dir():
            return []
        return sorted(p.name for p in self.layers_dir.iterdir() if p.is_dir())

    def folder_of(self, spec_id: str) -> Optional[Path]:
        if (self.behavior_dir / spec_id).is_dir():
            return self.behavior_dir / spec_id
        if (self.layers_dir / spec_id).is_dir():
            return self.layers_dir / spec_id
        return None

    # -- specs -------------------------------------------------------------------------------------
    @property
    def specs(self) -> Dict[str, spec.Spec]:
        """Parsed specs by folder ID (areas first, then layers); folders without ``spec.md`` are left out."""
        if self._specs is None:
            result = {}  # type: Dict[str, spec.Spec]
            for name in self.area_folders:
                path = self.behavior_dir / name / "spec.md"
                if path.is_file():
                    result[name] = spec.parse_spec(path, "area", name)
            for name in self.layer_folders:
                path = self.layers_dir / name / "spec.md"
                if path.is_file() and name not in result:
                    result[name] = spec.parse_spec(path, "layer", name)
            self._specs = result
        return self._specs

    def owner_of_rule(self, rule_id: str) -> Optional[str]:
        """Folder ID (area or layer) a rule ID belongs to: longest ID such that ``rule_id == <id>-F?<n>``."""
        best = None
        for name in list(self.area_folders) + list(self.layer_folders):
            if rule_id.startswith(name + "-") and re.match(r"^F?[1-9][0-9]*$", rule_id[len(name) + 1:]):
                if best is None or len(name) > len(best):
                    best = name
        return best

    def all_entries(self) -> List[spec.Entry]:
        entries = []  # type: List[spec.Entry]
        for item in self.specs.values():
            entries.extend(item.entries)
        return entries

    def entry_map(self) -> Dict[str, spec.Entry]:
        """Rule and fixed-requirement entries by ID (first occurrence wins)."""
        result = {}  # type: Dict[str, spec.Entry]
        for entry in self.all_entries():
            result.setdefault(entry.id, entry)
        return result

    # -- decisions ---------------------------------------------------------------------------------
    @property
    def decisions(self) -> List[decisions.Decision]:
        if self._decisions is None:
            found = []  # type: List[decisions.Decision]
            for kind, base, names in (("area", self.behavior_dir, self.area_folders),
                                      ("layer", self.layers_dir, self.layer_folders)):
                for name in names:
                    folder = base / name / "decisions"
                    if not folder.is_dir():
                        continue
                    for path in sorted(folder.iterdir()):
                        if path.is_file() and path.suffix == ".md" and path.name != "index.md":
                            found.append(decisions.parse_decision(path, name, kind))
            self._decisions = found
        return self._decisions

    def decision_map(self) -> Dict[str, decisions.Decision]:
        result = {}  # type: Dict[str, decisions.Decision]
        for item in self.decisions:
            result.setdefault(item.effective_id, item)
        return result

    # -- overview, audit, comparisons --------------------------------------------------------------
    @property
    def overview(self) -> overview.Overview:
        if self._overview is None:
            self._overview = overview.parse_overview(self.behavior_dir / "overview.md")
        return self._overview

    @property
    def audit_dir(self) -> Path:
        return self.amber / "audit"

    @property
    def events(self) -> List[audit.Event]:
        if self._events is None:
            found = []  # type: List[audit.Event]
            if self.audit_dir.is_dir():
                for path in sorted(self.audit_dir.iterdir()):
                    if path.is_file() and path.suffix == ".md" and path.name != "index.md":
                        found.append(audit.parse_event(path))
            self._events = found
        return self._events

    @property
    def comparisons(self) -> List[comparisons.Comparison]:
        if self._comparisons is None:
            self._comparisons = comparisons.list_comparisons(self.layers_dir)
        return self._comparisons

    # -- inbox -------------------------------------------------------------------------------------
    @property
    def inbox_dir(self) -> Path:
        return self.amber / "inbox"

    def inbox_files(self) -> List[Path]:
        """Inbox files that are notes (not ``questions.md``, ``requests.md``, ``status.json``, ``request.json``, the archive)."""
        base = self.inbox_dir
        if not base.is_dir():
            return []
        skip = {"questions.md", "requests.md", "status.json", "request.json"}
        return sorted(p for p in base.iterdir() if p.is_file() and p.name not in skip and not p.name.startswith("."))

    def questions(self) -> List[inbox.Question]:
        path = self.inbox_dir / "questions.md"
        return inbox.parse_questions(path) if path.is_file() else []

    def inbox_summary(self) -> Dict[str, Any]:
        """Counts and the state of the inbox (section 3.8.1); see :mod:`sdd_amber.inbox.status`."""
        from sdd_amber.inbox import status as inbox_status
        return inbox_status.summary(self)
