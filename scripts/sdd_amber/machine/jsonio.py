"""JSON output with a fixed form: two-space indent, UTF-8, trailing newline, fixed key order."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, Iterable, Optional


def dumps(obj: Any) -> str:
    """Serialise ``obj`` the way every sdd-amber JSON file is written."""
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def now_iso() -> str:
    """Current local time, ISO 8601 with offset, whole seconds."""
    return datetime.now().astimezone().replace(microsecond=0).isoformat()


def order_keys(obj: Dict[str, Any], order: Iterable[str]) -> Dict[str, Any]:
    """Return a copy of ``obj`` with the keys in ``order`` first; remaining keys keep their order."""
    result = {}
    for key in order:
        if key in obj:
            result[key] = obj[key]
    for key, value in obj.items():
        if key not in result:
            result[key] = value
    return result


def document(name: str, body: Dict[str, Any]) -> Dict[str, Any]:
    """Start a document with ``schema`` and ``schemaVersion`` followed by ``body``."""
    result = {"schema": "sdd-amber/" + name, "schemaVersion": 1}
    result.update(body)
    return result


def error_document(code: str, message: str, ref: Optional[str] = None) -> Dict[str, Any]:
    """The document every failing ``--json`` command prints."""
    return document("error", {"error": {"code": code, "message": message, "ref": ref}})
