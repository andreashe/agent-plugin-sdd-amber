"""``amber.json``: reading, checking and writing with the key order of section 3.11."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber import SUPPORTED_FORMAT_VERSION
from sdd_amber.machine import jsonio
from sdd_amber.machine.validator import validate_named
from sdd_amber.notify import config as notify_config
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

KEY_ORDER = ["formatVersion", "projectVersion", "layers", "areaPaths", "testPaths", "testCommand", "testReport",
             "testRuleTagPattern", "models", "architecture", "lintOnEdit", "lintRules", "lintCheckCommand",
             "goldenCommand", "apiExportCommand", "presetSources", "installedPresets", "hooks", "extract",
             "rebuild", "implement", "resolve", "release", "inbox", "notifications", "counters"]
ALLOWED_MODELS = ("haiku", "sonnet", "opus", "fable", "inherit")
ID_PATTERN = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
MAX_ID_LENGTH = 30


# The project's own commands: argument lists that run as soon as they are set (api-74).
COMMAND_KEYS = ("testCommand", "lintRules", "lintCheckCommand", "goldenCommand", "apiExportCommand")


def project_commands(config: Dict[str, Any]) -> Dict[str, Any]:
    """The five project command keys of an ``amber.json`` dict; missing keys count as ``null``."""
    return {key: config.get(key) for key in COMMAND_KEYS}


def has_commands(config: Dict[str, Any]) -> bool:
    return any(value not in (None, [], "") for value in project_commands(config).values())


def config_path(root: Path) -> Path:
    return Path(root) / ".amber" / "amber.json"


def read_config(root: Path) -> Tuple[Optional[Dict[str, Any]], Optional[Tuple[str, str]]]:
    """Read ``amber.json``. Returns ``(data, None)`` or ``(None, (code, message))``."""
    path = config_path(root)
    if not path.is_file():
        return None, ("config-missing", ".amber/amber.json is missing")
    try:
        data = json.loads(read_text_lf(path))
    except (OSError, ValueError) as exc:
        return None, ("config-json", ".amber/amber.json is not valid JSON: %s" % exc)
    if not isinstance(data, dict):
        return None, ("config-json", ".amber/amber.json must contain a JSON object")
    return data, None


def ordered_config(data: Dict[str, Any]) -> Dict[str, Any]:
    """Keys in the order of section 3.11; unknown keys keep their relative order after the known ones."""
    return jsonio.order_keys(data, KEY_ORDER)


def write_config(root: Path, data: Dict[str, Any]) -> None:
    """Write ``amber.json`` atomically: two-space indent, trailing newline, ordered keys, unknown keys kept."""
    atomic_write_text(config_path(root), jsonio.dumps(ordered_config(data)))


def config_issues(data: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Errors of section 8.1 for ``amber.json``: ``[(code, message)]``."""
    issues = []  # type: List[Tuple[str, str]]
    if "formatVersion" not in data:
        issues.append(("config-format-version", "amber.json has no formatVersion"))
    for message in validate_named(data, "amber"):
        if "formatVersion" in message and "missing" in message:
            continue
        code = "config-model" if message.startswith("$.models.") else "config-type"
        issues.append((code, "amber.json: " + message))
    pattern = data.get("testRuleTagPattern")
    if isinstance(pattern, str):
        try:
            if "rule" not in re.compile(pattern).groupindex:
                issues.append(("config-type", "amber.json: testRuleTagPattern needs a named group 'rule'"))
        except re.error as exc:
            issues.append(("config-type", "amber.json: testRuleTagPattern is not a valid regular expression: %s" % exc))
    layers = data.get("layers")
    if isinstance(layers, list) and len(set(map(str, layers))) != len(layers):
        issues.append(("config-type", "amber.json: layers contains duplicates"))
    return issues + notify_config.issues(data)


def notification_issues(data: Dict[str, Any]) -> List[str]:
    """The problems that forbid every delivery: those of the list ``notifications``."""
    return [message for _, message in config_issues(data) if "notification" in message]


def format_version(data: Dict[str, Any]) -> Optional[int]:
    value = data.get("formatVersion")
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def format_check(data: Dict[str, Any]) -> str:
    """``ok`` | ``needs-migrate`` | ``too-new`` (section 3.13)."""
    version = format_version(data)
    if version is None or version < SUPPORTED_FORMAT_VERSION:
        return "needs-migrate"
    if version > SUPPORTED_FORMAT_VERSION:
        return "too-new"
    return "ok"


def valid_id(name: str) -> Optional[str]:
    """``None`` when ``name`` is a valid area or layer ID (section 3.1), else the reason."""
    if not ID_PATTERN.match(name):
        return "must match [a-z][a-z0-9]*(-[a-z0-9]+)*"
    if len(name) > MAX_ID_LENGTH:
        return "must be at most %d characters long" % MAX_ID_LENGTH
    return None
