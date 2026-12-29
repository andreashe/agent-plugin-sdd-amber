"""Deliver changed documents to the active targets, after every command and hook."""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from sdd_amber.blueprint.config import notification_issues, read_config
from sdd_amber.machine import jsonio
from sdd_amber.notify import config as targets_mod, documents, session as session_mod
from sdd_amber.notify.config import NotifyError
from sdd_amber.notify.documents import Item
from sdd_amber.platform import locking, trust
from sdd_amber.platform.fsio import atomic_write_text

HOOK_SECONDS = 3.0
FIRST_WAIT, LONGEST_WAIT = 5, 300      # seconds until a failed target is tried again
LOCK_NAME = "notify.lock"
# keys of a target that do not say who receives the documents
_NOT_CONNECTION = ("enabled", "send", "whenEnv", "unlessEnv", "timeoutSeconds", "maxBytes")


def state_path(root: Path) -> Path:
    return Path(root) / ".amber" / ".state" / "notify.json"


def load_state(root: Path) -> Dict[str, Any]:
    try:
        data = json.loads(state_path(root).read_text(encoding="utf-8")).get("targets")
        return {k: v for k, v in data.items() if isinstance(v, dict)} if isinstance(data, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def _save_state(root: Path, state: Dict[str, Any]) -> None:
    atomic_write_text(state_path(root), jsonio.dumps(jsonio.document("notify-state", {"targets": state})))


def envelope(session: Optional[str], messages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """The wrapper of notify-F2."""
    return {"type": "amber", "version": 1, "runtimeSessionId": session, "time": jsonio.now_iso(),
            "messages": messages}


def _size(value: Any) -> int:
    return len(json.dumps(value, ensure_ascii=False).encode("utf-8"))


def _message(item: Item) -> Dict[str, Any]:
    return {"type": item.kind, "time": item.time, "content": item.content}


def _announcement(item: Item) -> Dict[str, Any]:
    """A document above the limit: everything but its content (notify-10)."""
    return {"type": item.kind, "time": item.time, "content": None,
            "omitted": {"reason": "too-large", "bytes": _size(item.content), "file": item.rel}}


class Delivery:
    """One message to one target: the wrapper and the items it carries."""

    def __init__(self, items: List[Item], document: Dict[str, Any]) -> None:
        self.items, self.document = items, document


def deliveries(target: Mapping[str, Any], items: List[Item], session: Optional[str]) -> List[Delivery]:
    if not items:
        return []
    limit = targets_mod.max_bytes(target)
    together = envelope(session, [_message(item) for item in items])
    if target["type"] != "rest" and _size(together) <= limit:
        return [Delivery(items, together)]
    result = []
    for item in items:
        single = envelope(session, [_message(item)])
        result.append(Delivery([item], single if _size(single) <= limit else envelope(session, [_announcement(item)])))
    return result


def _fingerprint(target: Mapping[str, Any], session: Optional[str]) -> str:
    """Changes when the receiver is another one: other connection values or another session (notify-7)."""
    connection = {k: v for k, v in target.items() if k not in _NOT_CONNECTION}
    return hashlib.sha256(json.dumps([connection, session], sort_keys=True).encode("utf-8")).hexdigest()


def _entry(state: Dict[str, Any], name: str, mark: str) -> Dict[str, Any]:
    entry = state.get(name) or {}
    if entry.get("target") != mark or not isinstance(entry.get("sent"), dict):
        return {"target": mark, "sent": {}, "lastDeliveryAt": None, "failures": 0, "lastError": None, "retryAt": None}
    return entry


def _send_all(target: Dict[str, Any], entry: Dict[str, Any], items: List[Item], session: Optional[str],
              env: Mapping[str, str], deadline: Optional[float]) -> int:
    sender = importlib.import_module("sdd_amber.notify." + target["type"])
    count = 0
    for delivery in deliveries(target, items, session):
        limit = targets_mod.timeout_of(target)
        if deadline is not None:
            limit = min(limit, deadline - time.monotonic())
            if limit < 0.1:
                break     # what is left is not marked as delivered, so the next command sends it
        sender.send(target, json.dumps(delivery.document, ensure_ascii=False), session, delivery.items[0].kind, env,
                    limit)
        entry["sent"].update({item.key: item.mark for item in delivery.items})
        entry["lastDeliveryAt"] = jsonio.now_iso()
        count += len(delivery.items)
    return count


def _serve(root: Path, target: Dict[str, Any], state: Dict[str, Any], session: Optional[str],
           env: Mapping[str, str], deadline: Optional[float], force: bool) -> Optional[Dict[str, Any]]:
    """Handle one target; returns its result, or ``None`` when nothing was done."""
    name = target["name"]
    entry = _entry(state, name, _fingerprint(target, session))
    if not force and (entry.get("retryAt") or 0) > time.time():
        return None
    items = documents.changed(root, target["send"], entry["sent"], force)
    if not items:
        return None
    state[name] = entry
    try:
        count = _send_all(target, entry, items, session, env, deadline)
    except Exception as exc:  # whatever a sender meets, the command must go on (notify-5)
        message = str(exc) if isinstance(exc, NotifyError) else "internal error (%s)" % type(exc).__name__
        failures = int(entry.get("failures") or 0) + 1
        wait = min(LONGEST_WAIT, FIRST_WAIT * 2 ** min(failures - 1, 10))
        entry.update({"failures": failures, "lastError": {"at": jsonio.now_iso(), "message": message},
                      "retryAt": int(time.time()) + wait})
        return {"target": name, "result": "failed", "documents": 0, "error": message}
    if count == 0:
        return None
    entry.update({"failures": 0, "lastError": None, "retryAt": None})
    return {"target": name, "result": "ok", "documents": count, "error": None}


def publish(root: Path, config: Mapping[str, Any], env: Optional[Mapping[str, str]] = None,
            budget: Optional[float] = None, force: bool = False, only: Optional[str] = None) -> List[Dict[str, Any]]:
    """Deliver what changed (``force``: everything); ``budget`` limits the total time in seconds.
    Nothing is sent without trust (notify-4) or with faulty settings."""
    env = os.environ if env is None else env
    if not targets_mod.enabled(config) or notification_issues(dict(config)):
        return []
    chosen = [t for t in targets_mod.active(config, env) if only in (None, t["name"])]
    if not chosen or not trust.is_trusted(root, dict(config)):
        return []
    deadline = None if budget is None else time.monotonic() + budget
    results = []  # type: List[Dict[str, Any]]
    with locking.hold(root, timeout=30 if budget is None else 0.5, name=LOCK_NAME):   # keeps deliveries in order
        state, session = load_state(root), session_mod.read(root)
        for target in chosen:
            result = _serve(root, target, state, session, env, deadline, force)
            if result is not None:
                results.append(result)
        if results:
            _save_state(root, state)
    return results


def after_change(root: Optional[Path], budget: Optional[float] = None) -> None:
    """The call at the end of every command and hook. Never raises, never prints."""
    if root is None:
        return
    try:
        config, error = read_config(root)
        if error is None and config and config.get("notifications"):
            publish(root, config, budget=budget)
    except Exception:  # a delivery problem never changes the result of a command
        pass
