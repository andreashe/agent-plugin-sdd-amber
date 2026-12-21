"""Glob matching with ``*`` (one segment), ``**`` (any number of segments), ``?`` and ``{a,b}`` (section 3.11)."""
from __future__ import annotations

import re
from typing import Dict, Iterable, List

_CACHE = {}  # type: Dict[str, "re.Pattern[str]"]


def _expand_braces(pattern: str) -> List[str]:
    start = pattern.find("{")
    if start < 0:
        return [pattern]
    depth = 0
    for index in range(start, len(pattern)):
        if pattern[index] == "{":
            depth += 1
        elif pattern[index] == "}":
            depth -= 1
            if depth == 0:
                inner = pattern[start + 1:index]
                options, level, current = [], 0, ""
                for char in inner:
                    if char == "," and level == 0:
                        options.append(current)
                        current = ""
                        continue
                    level += (char == "{") - (char == "}")
                    current += char
                options.append(current)
                result = []
                for option in options:
                    result.extend(_expand_braces(pattern[:start] + option + pattern[index + 1:]))
                return result
    return [pattern]


def _segment_regex(segment: str) -> str:
    out = ""
    for char in segment:
        if char == "*":
            out += "[^/]*"
        elif char == "?":
            out += "[^/]"
        else:
            out += re.escape(char)
    return out


def _one_to_regex(pattern: str) -> str:
    segments = pattern.split("/")
    out = ""
    for index, segment in enumerate(segments):
        last = index == len(segments) - 1
        if segment == "**":
            out += ".*" if last else "(?:[^/]+/)*"
        else:
            out += _segment_regex(segment) + ("" if last else "/")
    return out


def glob_to_regex(pattern: str) -> "re.Pattern[str]":
    """Compile a glob pattern to a regular expression (cached)."""
    pattern = pattern.replace("\\", "/")
    if pattern not in _CACHE:
        alternatives = [_one_to_regex(item) for item in _expand_braces(pattern)]
        _CACHE[pattern] = re.compile("^(?:" + "|".join(alternatives) + ")$")
    return _CACHE[pattern]


def match(pattern: str, path: str) -> bool:
    """Does ``path`` (relative, forward slashes) match ``pattern``?

    ``**`` as a whole segment matches zero or more segments, so ``src/**`` matches ``src/a/b.py``
    and ``**/*.py`` matches ``x.py`` and ``a/b/x.py``.
    """
    text = path.replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return bool(glob_to_regex(pattern).match(text))


def match_any(patterns: Iterable[str], path: str) -> bool:
    return any(match(pattern, path) for pattern in patterns)
