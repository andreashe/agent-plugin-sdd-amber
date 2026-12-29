"""Target ``rest``: one request per document to an address with the session and the kind of document (notify-F4)."""
from __future__ import annotations

from typing import Any, Mapping, Optional
from urllib.parse import quote

from sdd_amber.notify import config, web

NO_SESSION = "none"


def send(target: Mapping[str, Any], body: str, session: Optional[str], kind: str, env: Mapping[str, str],
         timeout: float) -> None:
    url = config.text(target, "url", env)
    url = url.replace("{runtimeSessionId}", quote(session or NO_SESSION, safe="")).replace("{type}", quote(kind))
    headers = {"Content-Type": "application/json; charset=utf-8", "User-Agent": "sdd-amber"}
    for name, value in (target.get("headers") or {}).items():
        headers[name] = config.expand(str(value), env)
    web.call(target.get("method") or "PUT", url, headers, body.encode("utf-8"), timeout)
