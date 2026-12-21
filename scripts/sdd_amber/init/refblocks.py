"""The reference block in ``CLAUDE.md`` and ``AGENTS.md`` (section 3.10)."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, List, Optional

from sdd_amber.platform.fsio import atomic_write_text, read_text

START = "<!-- sdd-amber -->"
END = "<!-- /sdd-amber -->"
CLAUDE_TEXT = "This project uses sdd-amber. Before changing behavior, follow the rules in @.amber/README.md"
AGENTS_TEXT = "This project uses sdd-amber. Before changing behavior, read `.amber/README.md` and follow it."
_BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END) + r"\n?", re.DOTALL)


def block_text(kind: str) -> str:
    """The block for ``"claude"`` or ``"agents"``, without trailing newline."""
    return "%s\n%s\n%s" % (START, CLAUDE_TEXT if kind == "claude" else AGENTS_TEXT, END)


def apply_block(text: str, kind: str) -> str:
    """Return ``text`` with exactly one block of ``kind`` (existing blocks are replaced, extra ones removed)."""
    block = block_text(kind) + "\n"
    matches = list(_BLOCK_RE.finditer(text))
    if not matches:
        if not text.strip():
            return block
        return text.rstrip("\n") + "\n\n" + block
    result, last = [], 0
    for position, match in enumerate(matches):
        result.append(text[last:match.start()])
        if position == 0:
            result.append(block)
        last = match.end()
    result.append(text[last:])
    return "".join(result)


def _same_file(first: Path, second: Path) -> bool:
    try:
        return first.exists() and second.exists() and os.path.samefile(str(first), str(second))
    except OSError:
        return False


def write_reference_blocks(root: Path, only_missing: bool = False) -> List[str]:
    """Add or refresh the blocks. Idempotent. Returns the names of the files that changed.

    With ``only_missing`` a file that already contains a block is left alone (repair mode).

    If one file is a link to the other, the block is written once, in the ``CLAUDE.md`` form.
    """
    root = Path(root)
    claude, agents = root / "CLAUDE.md", root / "AGENTS.md"
    changed = []  # type: List[str]
    if _same_file(claude, agents):
        targets = [("CLAUDE.md", claude, "claude")]
    else:
        targets = [("CLAUDE.md", claude, "claude"), ("AGENTS.md", agents, "agents")]
    for name, path, kind in targets:
        text, newline = read_text(path) if path.exists() else ("", "\n")
        if only_missing and START in text:
            continue
        new_text = apply_block(text, kind)
        if new_text != text or not path.exists():
            atomic_write_text(path, new_text, newline if path.exists() else None)
            changed.append(name)
    return changed


def _state(path: Path, kind: str) -> str:
    if not path.is_file():
        return "missing"
    text, _ = read_text(path)
    if START not in text:
        return "missing-block"
    return "ok" if apply_block(text, kind) == text else "stale"


def reference_status(root: Path) -> Dict[str, object]:
    """``claude`` / ``agents``: ``ok`` | ``missing`` (no file) | ``missing-block`` | ``stale``;
    ``rulebookImport``: whether the rulebook is imported into the session through ``CLAUDE.md``."""
    root = Path(root)
    claude, agents = root / "CLAUDE.md", root / "AGENTS.md"
    claude_state = _state(claude, "claude")
    agents_state = claude_state if _same_file(claude, agents) else _state(agents, "agents")
    imported = False
    if claude.is_file():
        text, _ = read_text(claude)
        imported = "@.amber/README.md" in text
        if not imported and re.search(r"(?m)^@AGENTS\.md\s*$", text) and agents.is_file():
            imported = "@.amber/README.md" in read_text(agents)[0]
    return {"claude": claude_state, "agents": agents_state, "rulebookImport": imported}
