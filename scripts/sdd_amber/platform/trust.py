"""Trust (api-71): SHA-256 of the canonical JSON of the five project command keys and, when there are any, the
switched-on notification targets. Without such targets the hash is the one of the commands alone."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Optional

from sdd_amber.machine import jsonio
from sdd_amber.notify import config as notify_config
from sdd_amber.platform.fsio import atomic_write_text

COMMAND_KEYS = ("testCommand", "lintRules", "lintCheckCommand", "goldenCommand", "apiExportCommand")


def command_keys_of(config: Dict[str, Any]) -> Dict[str, Any]:
    """The five command keys of an ``amber.json`` dict (missing keys count as ``null``) plus ``notifications`` with the
    switched-on targets, when there are any."""
    values = {key: config.get(key) for key in COMMAND_KEYS}
    enabled = notify_config.enabled(config)
    if enabled:
        values["notifications"] = enabled
    return values


def has_commands(config: Dict[str, Any]) -> bool:
    return any(value not in (None, [], "") for value in command_keys_of(config).values())


def canonical_json(config: Dict[str, Any]) -> str:
    """Canonical JSON of what needs trust: sorted keys, compact separators, UTF-8 characters kept."""
    return json.dumps(command_keys_of(config), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_hash(config: Dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(config).encode("utf-8")).hexdigest()


def trust_path(root: Path) -> Path:
    return Path(root) / ".amber" / ".state" / "trust.json"


def stored_hash(root: Path) -> Optional[str]:
    try:
        with open(str(trust_path(root)), encoding="utf-8") as handle:
            data = json.load(handle)
        value = data.get("hash")
        return value if isinstance(value, str) else None
    except (OSError, ValueError, AttributeError):
        return None


def is_trusted(root: Path, config: Dict[str, Any]) -> bool:
    """True when the stored hash equals the hash of the current commands."""
    stored = stored_hash(root)
    return stored is not None and stored == compute_hash(config)


def store_trust(root: Path, config: Dict[str, Any]) -> str:
    """Store the hash of the current commands; returns it."""
    digest = compute_hash(config)
    document = jsonio.document("trust-state", {"hash": digest, "trustedAt": jsonio.now_iso(),
                                               "commands": command_keys_of(config)})
    atomic_write_text(trust_path(root), jsonio.dumps(document))
    return digest
