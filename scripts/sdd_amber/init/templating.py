"""Placeholder substitution for ``templates/`` files (see ``templates/README.md``)."""
from __future__ import annotations

import re
from typing import Dict

_PLACEHOLDER = re.compile(r"\{([a-z0-9_]+)\}")
_LONE = re.compile(r"^\s*\{([a-z0-9_]+)\}\s*$")


def render(template: str, values: Dict[str, str]) -> str:
    """Replace ``{name}`` by ``values[name]`` (a missing value is the empty string).

    A line that consists of one placeholder only and has an empty value is removed. A value that ends
    with a newline (row placeholders) is inserted without the extra blank line.
    """
    out = []
    for line in template.split("\n"):
        lone = _LONE.match(line)
        if lone:
            value = values.get(lone.group(1), "")
            if value == "":
                continue
            out.append(value[:-1] if value.endswith("\n") else value)
            continue
        out.append(_PLACEHOLDER.sub(lambda m: values.get(m.group(1), ""), line))
    return "\n".join(out)
