"""``.amber/README.md``: managed block, generated block (areas and layers), project-specific part (section 3.9)."""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

GENERATED_START = "<!-- amber:generated:start -->"
GENERATED_END = "<!-- amber:generated:end -->"
MANAGED_START_RE = re.compile(r"<!-- amber:managed:start version=(\d+) -->")
MANAGED_END = "<!-- amber:managed:end -->"
MAX_LINES = 150


def generated_block(text: str) -> Optional[str]:
    """Content between the generated markers (without the marker lines), or ``None`` when absent."""
    start = text.find(GENERATED_START)
    end = text.find(GENERATED_END)
    if start < 0 or end < start:
        return None
    return text[start + len(GENERATED_START):end].strip("\n")


def replace_generated(text: str, content: str) -> str:
    """Replace the content between the generated markers; ``text`` unchanged when the markers are missing."""
    start = text.find(GENERATED_START)
    end = text.find(GENERATED_END)
    if start < 0 or end < start:
        return text
    return text[:start + len(GENERATED_START)] + "\n" + content.strip("\n") + "\n" + text[end:]


def managed_block(text: str) -> Optional[str]:
    """The managed block including both marker lines, or ``None``."""
    match = MANAGED_START_RE.search(text)
    end = text.find(MANAGED_END)
    if not match or end < match.start():
        return None
    return text[match.start():end + len(MANAGED_END)]


def render_generated(areas: List[Tuple[str, str]], layers: List[Tuple[str, str]]) -> str:
    """The list of areas and layers: ``[(id, one-line description)]`` each."""
    out = ["Areas (`behavior/<area>/spec.md`):"]
    out += ["- `%s` \u2013 %s" % (ident, description) for ident, description in areas]
    out.append("Layers (`layers/<layer>/spec.md`):")
    out += ["- `%s` \u2013 %s" % (ident, description) for ident, description in layers]
    return "\n".join(out)
