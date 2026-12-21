"""``sdd-amber detect``: languages, test command, test paths, JUnit options and lint tools from project files.

Detection only reads files. It never runs a detected command (rule init-12).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from sdd_amber.blueprint.config import valid_id
from sdd_amber.platform.fsio import read_text_lf

SOURCE_DIRS = ("src", "lib", "app", "packages")


def _read(path: Path) -> str:
    try:
        return read_text_lf(path)
    except OSError:
        return ""


def _add(items: List[Any], value: Any) -> None:
    if value not in items:
        items.append(value)


def detect(root: Path) -> Dict[str, Any]:
    """Inspect ``root``; returns the detection result (see the ``detect`` schema)."""
    root = Path(root)
    languages = []  # type: List[str]
    evidence = []   # type: List[str]
    lint_tools = []  # type: List[str]
    notes = []      # type: List[str]
    test_command = None   # type: Optional[List[str]]
    test_paths = []       # type: List[str]
    report = None         # type: Optional[Dict[str, str]]
    confidence = "none"

    def found(name: str) -> bool:
        if (root / name).is_file():
            evidence.append(name)
            return True
        return False

    if found("package.json"):
        _add(languages, "javascript")
        try:
            package = json.loads(_read(root / "package.json"))
        except ValueError:
            package = {}
            notes.append("package.json is not valid JSON")
        scripts = package.get("scripts", {}) if isinstance(package, dict) else {}
        deps = {}
        for key in ("dependencies", "devDependencies"):
            if isinstance(package, dict) and isinstance(package.get(key), dict):
                deps.update(package[key])
        if any(name in deps for name in ("typescript", "ts-node")) or (root / "tsconfig.json").is_file():
            _add(languages, "typescript")
        if isinstance(scripts, dict) and scripts.get("test") and "no test specified" not in str(scripts["test"]):
            test_command = ["npm", "test"]
            confidence = "medium"
            body = str(scripts["test"])
            if "jest" in body or "jest" in deps:
                notes.append("jest can write JUnit XML with the jest-junit reporter")
            if "vitest" in body or "vitest" in deps:
                notes.append("vitest can write JUnit XML with --reporter=junit --outputFile=reports/junit.xml")
        if "eslint" in deps:
            _add(lint_tools, "eslint")
        if "prettier" in deps:
            _add(lint_tools, "prettier")
        if (root / "tests").is_dir() or (root / "test").is_dir():
            test_paths = ["tests/**" if (root / "tests").is_dir() else "test/**"]
        elif (root / "__tests__").is_dir():
            test_paths = ["__tests__/**"]
    py_text = _read(root / "pyproject.toml") if found("pyproject.toml") else ""
    has_py = bool(py_text) or found("setup.py") or found("setup.cfg") or found("requirements.txt")
    if has_py or any(root.glob("*.py")) or (root / "tests").is_dir() and any((root / "tests").glob("*.py")):
        _add(languages, "python")
    if py_text or (root / "tests").is_dir() and any((root / "tests").glob("test_*.py")):
        uses_pytest = "pytest" in py_text or (root / "pytest.ini").is_file() or (root / "conftest.py").is_file()
        if test_command is None and (uses_pytest or py_text):
            if uses_pytest:
                test_command = ["python", "-m", "pytest", "--junitxml=reports/junit.xml"]
                report = {"format": "junit", "path": "reports/junit.xml"}
                confidence = "medium"
            else:
                test_command = ["python", "-m", "unittest", "discover", "-s", "tests"]
                confidence = "low"
                notes.append("unittest writes no JUnit XML by itself; configure a runner that does, or use coarse mode")
            test_paths = test_paths or ["tests/**"]
        elif test_command is None and (root / "tests").is_dir():
            test_command = ["python", "-m", "unittest", "discover", "-s", "tests"]
            confidence = "low"
            test_paths = ["tests/**"]
            notes.append("unittest writes no JUnit XML by itself; configure a runner that does, or use coarse mode")
        for tool in ("ruff", "flake8", "black", "mypy", "pylint"):
            if re.search(r"(?m)^\[tool\.%s\b" % tool, py_text) or (root / (tool + ".toml")).is_file():
                _add(lint_tools, tool)
    if found("Cargo.toml"):
        _add(languages, "rust")
        if test_command is None:
            test_command = ["cargo", "test"]
            confidence = "medium"
            test_paths = test_paths or ["tests/**", "src/**"]
            notes.append("cargo test writes no JUnit XML by itself (cargo2junit or cargo-nextest can)")
        _add(lint_tools, "clippy")
        _add(lint_tools, "rustfmt")
    if found("go.mod"):
        _add(languages, "go")
        if test_command is None:
            test_command = ["go", "test", "./..."]
            confidence = "medium"
            test_paths = test_paths or ["**/*_test.go"]
            notes.append("gotestsum --junitfile reports/junit.xml writes JUnit XML for go test")
        _add(lint_tools, "go vet")
        _add(lint_tools, "gofmt")
    if found("pom.xml"):
        _add(languages, "java")
        if test_command is None:
            test_command = ["mvn", "test"]
            confidence = "medium"
            test_paths = test_paths or ["src/test/**"]
            notes.append("Maven writes one JUnit XML file per test class to target/surefire-reports; "
                         "precise mode needs one merged report")
    if found("build.gradle") or found("build.gradle.kts"):
        _add(languages, "java")
        if test_command is None:
            test_command = ["gradle", "test"]
            confidence = "medium"
            test_paths = test_paths or ["src/test/**"]
            notes.append("Gradle writes JUnit XML files to build/test-results/test; precise mode needs one merged report")
    if found("Makefile"):
        if test_command is None and re.search(r"(?m)^test\s*:", _read(root / "Makefile")):
            test_command = ["make", "test"]
            confidence = "low"
    proposed = {}  # type: Dict[str, List[str]]
    for directory in SOURCE_DIRS:
        base = root / directory
        if base.is_dir():
            for child in sorted(base.iterdir()):
                if child.is_dir() and not child.name.startswith((".", "_")) and valid_id(child.name.replace("_", "-")) is None:
                    proposed[child.name.replace("_", "-")] = ["%s/%s/**" % (directory, child.name)]
            if proposed:
                break
    if report is None:
        notes.append("no JUnit report configured: test results are coarse (exit code only)") if test_command else None
    return {
        "languages": languages,
        "evidence": evidence,
        "testCommand": test_command,
        "testPaths": test_paths,
        "testReport": report,
        "lintTools": lint_tools,
        "proposedAreaPaths": proposed,
        "confidence": confidence,
        "notes": [note for note in notes if note],
    }
