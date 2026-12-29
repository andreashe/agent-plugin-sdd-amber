"""The list ``notifications`` of ``amber.json``: which targets exist, which are active, and their values."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Mapping, Tuple

KINDS = ("status", "progress", "audit", "request", "inbox", "last-run", "run-state", "log")
TYPES = ("sqs", "kinesis", "mq", "rest")
MAX_BYTES = {"sqs": 1000000, "kinesis": 1000000, "mq": 10000000, "rest": 10000000}
DEFAULT_TIMEOUT = 5.0
SECRET_HEADERS = ("authorization", "x-api-key", "cookie")
_VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
_REQUIRED = {"sqs": ("queueUrl",), "kinesis": (), "mq": ("engine", "url"), "rest": ("url",)}


class NotifyError(Exception):
    """A delivery that failed. The message is stored and shown, so it never contains a value of the environment."""


def targets(config: Mapping[str, Any]) -> List[Dict[str, Any]]:
    value = config.get("notifications")
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def enabled(config: Mapping[str, Any]) -> List[Dict[str, Any]]:
    return [target for target in targets(config) if target.get("enabled") is True]


def _matches(name: str, wanted: Any, env: Mapping[str, str]) -> bool:
    value = env.get(name)
    if not value:
        return False
    return wanted == "*" or value in (wanted if isinstance(wanted, list) else [wanted])


def conditions_met(target: Mapping[str, Any], env: Mapping[str, str]) -> bool:
    """``whenEnv``: all must match; ``unlessEnv``: none may match."""
    when, unless = target.get("whenEnv") or {}, target.get("unlessEnv") or {}
    return all(_matches(k, v, env) for k, v in when.items()) and not any(
        _matches(k, v, env) for k, v in unless.items())


def active(config: Mapping[str, Any], env: Mapping[str, str]) -> List[Dict[str, Any]]:
    return [target for target in enabled(config) if conditions_met(target, env)]


def expand(value: str, env: Mapping[str, str]) -> str:
    """Replace every ``${NAME}``; a variable that is not set is an error."""
    def one(match: Any) -> str:
        name = match.group(1)
        if not env.get(name):
            raise NotifyError("environment variable %s is not set" % name)
        return env[name]
    return _VARIABLE.sub(one, value)


def text(target: Mapping[str, Any], key: str, env: Mapping[str, str], default: str = "") -> str:
    value = target.get(key)
    return expand(value, env) if isinstance(value, str) else default


def timeout_of(target: Mapping[str, Any]) -> float:
    return float(target.get("timeoutSeconds") or DEFAULT_TIMEOUT)


def max_bytes(target: Mapping[str, Any]) -> int:
    return int(target.get("maxBytes") or MAX_BYTES[target["type"]])


def _mq_issues(target: Mapping[str, Any]) -> List[str]:
    found = []
    if target.get("engine") == "activemq" and not target.get("destination"):
        found.append("destination is missing (for example /queue/amber)")
    if target.get("engine") == "rabbitmq" and not target.get("routingKey"):
        found.append("routingKey is missing (the queue name when no exchange is given)")
    if isinstance(target.get("password"), str) and not _VARIABLE.search(target["password"]):
        found.append("password must come from the environment, for example ${MQ_PASSWORD}")
    return found


def _rest_issues(target: Mapping[str, Any]) -> List[str]:
    url, found = str(target.get("url") or ""), []
    if url and not url.startswith(("https://", "http://", "${")):
        found.append("url must start with https:// or http://")
    if url:
        found += ["url must contain %s" % part for part in ("{runtimeSessionId}", "{type}") if part not in url]
    headers = target.get("headers") if isinstance(target.get("headers"), dict) else {}
    for name, value in headers.items():
        if name.lower() in SECRET_HEADERS and not _VARIABLE.search(str(value)):
            found.append("header %s must take its secret from the environment, for example ${API_TOKEN}" % name)
    return found


def _target_issues(target: Mapping[str, Any]) -> List[str]:
    kind = target.get("type")
    if kind not in TYPES:
        return []  # reported by the schema
    found = ["%s is missing" % key for key in _REQUIRED[kind] if not target.get(key)]
    if kind == "kinesis" and not (target.get("streamName") or target.get("streamArn")):
        found.append("streamName or streamArn is missing")
    if kind == "mq":
        found += _mq_issues(target)
    if kind == "rest":
        found += _rest_issues(target)
    return found


def issues(config: Mapping[str, Any]) -> List[Tuple[str, str]]:
    """Problems the JSON schema cannot express: ``[(code, message)]``."""
    result = []  # type: List[Tuple[str, str]]
    names = set()
    for target in targets(config):
        name = str(target.get("name"))
        if name in names:
            result.append(("config-notification", "amber.json: two notification targets are named %r" % name))
        names.add(name)
        result += [("config-notification", "amber.json: notification target %r: %s" % (name, message))
                   for message in _target_issues(target)]
    return result
