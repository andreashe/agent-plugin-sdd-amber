"""Automatic test setup: choose ``testCommand`` and ``testPaths`` without asking anybody.

Used by ``init-blueprint`` (from the project files) and by ``implement start`` (from the project files, else from the
language named in ``layers/tech``). The user wants no dialog here: the best default is chosen, stored, and reported in
the summary. Detection only reads files and never runs a command (rule init-12).

Trust (section 3.11): the command is recorded as trusted only when the project's other commands were already trusted
or do not exist. A blueprint that arrives with its own, untrusted commands keeps asking for ``sdd-amber trust``.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber.blueprint import config as config_mod
from sdd_amber.init import detect as detect_mod
from sdd_amber.platform import trust
from sdd_amber.platform.fsio import read_text_lf

# language -> (test command, test paths). Coarse mode (no JUnit report) is acceptable for daily development.
LANGUAGE_DEFAULTS = {
    "go": (["go", "test", "./..."], ["**/*_test.go"]),
    "python": (["python", "-m", "unittest", "discover"], ["tests/**", "**/test_*.py"]),
    "typescript": (["npm", "test"], ["**/*.test.ts", "**/*.spec.ts", "tests/**"]),
    "javascript": (["npm", "test"], ["**/*.test.js", "**/*.spec.js", "tests/**"]),
    "rust": (["cargo", "test"], ["tests/**", "src/**"]),
    "java": (["mvn", "test"], ["src/test/**"]),
}

# Case-sensitive on purpose: "go" is an ordinary English word, "Go" and "golang" are not.
_LANGUAGE_WORDS = [
    ("go", re.compile(r"\bGo(?:lang)?\b|\bgolang\b")),
    ("typescript", re.compile(r"\bTypeScript\b", re.I)),
    ("javascript", re.compile(r"\bJavaScript\b|\bNode\.?js\b", re.I)),
    ("python", re.compile(r"\bPython\b", re.I)),
    ("rust", re.compile(r"\bRust\b")),
    ("java", re.compile(r"\bJava\b")),
]


def language_from_tech_layer(root: Path) -> Optional[str]:
    """The implementation language named by the live rules and the accepted decisions of ``layers/tech``."""
    folder = Path(root) / ".amber" / "layers" / "tech"
    texts = []  # type: List[str]
    spec = folder / "spec.md"
    if spec.is_file():
        for line in read_text_lf(spec).splitlines():
            if line.lstrip().startswith("|") and "~~" not in line and "| removed" not in line:
                texts.append(line)
    decisions = folder / "decisions"
    if decisions.is_dir():
        for path in sorted(decisions.glob("D*.md")):
            body = read_text_lf(path)
            if re.search(r"(?mi)^- Status:\s*accepted\b", body):
                texts.append(path.stem.replace("-", " "))
                texts.append(body)
    haystack = "\n".join(texts)
    best = None  # type: Optional[Tuple[int, str]]
    for name, pattern in _LANGUAGE_WORDS:
        match = pattern.search(haystack)
        if match and (best is None or match.start() < best[0]):
            best = (match.start(), name)
    return best[1] if best else None


def configure(root: Path, use_tech_layer: bool = False) -> Dict[str, Any]:
    """Set ``testCommand`` and ``testPaths`` when ``testCommand`` is still unset.

    Returns ``{"changed": [...], "source": "detect"|"tech-layer"|None, "testCommand": [...]|None,
    "testPaths": [...], "trusted": bool, "language": str|None}``. Never raises for a missing or broken config.
    """
    root = Path(root)
    config, problem = config_mod.read_config(root)
    result = {"changed": [], "source": None, "testCommand": None, "testPaths": [], "trusted": False,
              "language": None}  # type: Dict[str, Any]
    if config is None:
        return result
    if config.get("testCommand"):
        result["testCommand"] = config.get("testCommand")
        result["trusted"] = trust.is_trusted(root, config)
        return result
    found = detect_mod.detect(root)
    command = None  # type: Optional[List[str]]
    paths = []      # type: List[str]
    if found.get("testCommand") and found.get("confidence") in ("medium", "high"):
        command, paths = list(found["testCommand"]), list(found.get("testPaths") or [])
        result["source"] = "detect"
        result["language"] = (found.get("languages") or [None])[0]
        if found.get("testReport"):
            config["testReport"] = found["testReport"]
    elif use_tech_layer:
        language = language_from_tech_layer(root)
        if language:
            command, paths = list(LANGUAGE_DEFAULTS[language][0]), list(LANGUAGE_DEFAULTS[language][1])
            result["source"] = "tech-layer"
            result["language"] = language
    if not command:
        return result
    others_trusted = trust.is_trusted(root, config) or not trust.has_commands(config)
    config["testCommand"] = command
    if paths and not config.get("testPaths"):
        config["testPaths"] = paths
    config_mod.write_config(root, config)
    result["changed"] = ["file:.amber/amber.json"]
    result["testCommand"] = command
    result["testPaths"] = list(config.get("testPaths") or [])
    if others_trusted:
        trust.store_trust(root, config)
        result["trusted"] = True
        result["changed"].append("file:.amber/.state/trust.json")
    return result
