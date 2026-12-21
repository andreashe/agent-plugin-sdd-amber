"""Reference strings (``rule:fees-7``) and reference objects (section 8.6)."""
from __future__ import annotations

import re
from typing import Any, Dict, Optional, Tuple

ID_RE = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
AREA_ID = re.compile("^" + ID_RE + "$")
RULE_ID = re.compile("^" + ID_RE + r"-F?[1-9][0-9]*$")
DECISION_ID = re.compile(r"^D\d{5,}$")
EVENT_ID = re.compile(r"^E\d{5,}$")
REQ_ID = re.compile(r"^E\d{5,}\.R\d+$")
QUESTION_ID = re.compile(r"^Q\d+$")
COMPARISON_ID = re.compile(r"^A\d{5,}$")
GOLDEN_ID = re.compile("^" + ID_RE + "/[^/\\s]+$")
FINDING_ID = re.compile(r"^[^#\s]+#F-[a-z0-9-]+-\d+$")

KINDS = ("area", "layer", "rule", "rationale", "decision", "event", "req", "question",
         "comparison", "finding", "golden", "file")

_CHECKS = {
    "area": AREA_ID, "layer": AREA_ID, "rule": RULE_ID, "rationale": RULE_ID,
    "decision": DECISION_ID, "event": EVENT_ID, "req": REQ_ID, "question": QUESTION_ID,
    "comparison": COMPARISON_ID, "finding": FINDING_ID, "golden": GOLDEN_ID,
}


class RefError(ValueError):
    """A reference string that is malformed."""


def make(kind: str, ident: str) -> str:
    """Build a reference string, e.g. ``make('rule', 'fees-7') == 'rule:fees-7'``."""
    return "%s:%s" % (kind, ident)


def parse(ref: str) -> Tuple[str, str]:
    """Split ``kind:id`` and check the ID pattern of the kind. Raises :class:`RefError`."""
    if ":" not in ref:
        raise RefError("not a reference: %r" % ref)
    kind, ident = ref.split(":", 1)
    if kind not in KINDS:
        raise RefError("unknown reference kind: %r" % kind)
    check = _CHECKS.get(kind)
    if check is not None and not check.match(ident):
        raise RefError("invalid %s ID: %r" % (kind, ident))
    if kind == "file" and not ident:
        raise RefError("empty file reference")
    return kind, ident


def guess_kind(ident: str) -> Optional[str]:
    """Guess the kind of a plain ID as written in Markdown files (every ID pattern is unambiguous)."""
    for kind in ("decision", "event", "req", "question", "comparison", "rule"):
        if _CHECKS[kind].match(ident):
            return kind
    return None


def ref_object(ref: str, path: Optional[str] = None, line: Optional[int] = None,
               anchor: Optional[str] = None) -> Dict[str, Any]:
    """Reference object: ``ref`` always, ``path``, ``line`` and ``anchor`` where known."""
    result = {"ref": ref}  # type: Dict[str, Any]
    if path is not None:
        result["path"] = path
    if line is not None:
        result["line"] = line
    if anchor is not None:
        result["anchor"] = anchor
    return result
