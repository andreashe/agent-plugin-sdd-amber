"""sdd-amber: spec-driven development helper (command-line program ``sdd-amber``).

Python 3.9+, standard library only. Package layout follows decision D00057:

* ``cli``        argparse dispatcher and the subcommand registry (see ``sdd_amber.cli``)
* ``blueprint``  discovery and parsers of the ``.amber/`` blueprint, ``validate``, ``index``, decisions
* ``machine``    JSON helpers, schemas, references, change log, last-run files
* ``platform``   atomic writes, paths, globs, process execution, trust, JUnit, test evaluation
* ``status``     the ``status`` command and ``status.json``
* ``init``       ``init-blueprint``, ``area add``, ``layer add``, ``detect``, ``CLAUDE.md`` blocks
"""
from __future__ import annotations

import json
from pathlib import Path

SUPPORTED_FORMAT_VERSION = 1

PACKAGE_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = PACKAGE_DIR.parent
PLUGIN_ROOT = SCRIPTS_DIR.parent

_VERSION_CACHE = []


def plugin_version() -> str:
    """Version of the plugin, read from ``.claude-plugin/plugin.json``."""
    if not _VERSION_CACHE:
        version = "0.0.0"
        try:
            with open(PLUGIN_ROOT / ".claude-plugin" / "plugin.json", encoding="utf-8") as handle:
                version = str(json.load(handle).get("version", version))
        except (OSError, ValueError):
            pass
        _VERSION_CACHE.append(version)
    return _VERSION_CACHE[0]
