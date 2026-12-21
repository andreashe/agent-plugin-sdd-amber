"""Minimal JSON Schema validator for the subset used in ``templates/schemas`` (see its README).

Supported: type (single name), properties, required, items, enum, const, additionalProperties
(false or schema), anyOf, oneOf, pattern, minimum, maximum, $ref into ``$defs``. ``format`` is ignored.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from sdd_amber import PLUGIN_ROOT

SCHEMA_DIR = PLUGIN_ROOT / "templates" / "schemas"
_CACHE = {}  # type: Dict[str, Dict[str, Any]]


def load_schema(name: str) -> Dict[str, Any]:
    """Load ``templates/schemas/<name>.schema.json`` (cached)."""
    if name not in _CACHE:
        with open(SCHEMA_DIR / (name + ".schema.json"), encoding="utf-8") as handle:
            _CACHE[name] = json.load(handle)
    return _CACHE[name]


def _type_ok(value: Any, type_name: str) -> bool:
    if type_name == "object":
        return isinstance(value, dict)
    if type_name == "array":
        return isinstance(value, list)
    if type_name == "string":
        return isinstance(value, str)
    if type_name == "boolean":
        return isinstance(value, bool)
    if type_name == "null":
        return value is None
    if type_name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if type_name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return True


def _resolve(schema: Dict[str, Any], root: Dict[str, Any]) -> Dict[str, Any]:
    ref = schema.get("$ref")
    if not ref:
        return schema
    if not ref.startswith("#/"):
        raise ValueError("only local $ref is supported: %s" % ref)
    node = root  # type: Any
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def _check(value: Any, schema: Dict[str, Any], root: Dict[str, Any], path: str, errors: List[str]) -> None:
    schema = _resolve(schema, root)
    if "const" in schema and (value != schema["const"] or type(value) != type(schema["const"])):
        errors.append("%s: must be %r" % (path, schema["const"]))
        return
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: %r is not one of %s" % (path, value, schema["enum"]))
        return
    if "anyOf" in schema:
        if not any(not validate(value, sub, root, path) for sub in schema["anyOf"]):
            errors.append("%s: matches none of the allowed forms" % path)
        return
    if "oneOf" in schema:
        matches = sum(1 for sub in schema["oneOf"] if not validate(value, sub, root, path))
        if matches != 1:
            errors.append("%s: must match exactly one of the allowed forms" % path)
        return
    type_name = schema.get("type")
    if type_name and not _type_ok(value, type_name):
        errors.append("%s: expected %s" % (path, type_name))
        return
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        errors.append("%s: %r does not match %s" % (path, value, schema["pattern"]))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append("%s: %r is below the minimum %r" % (path, value, schema["minimum"]))
        if "maximum" in schema and value > schema["maximum"]:
            errors.append("%s: %r is above the maximum %r" % (path, value, schema["maximum"]))
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append("%s: missing required key %r" % (path, key))
        additional = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in props:
                _check(item, props[key], root, "%s.%s" % (path, key), errors)
            elif additional is False:
                errors.append("%s: unexpected key %r" % (path, key))
            elif isinstance(additional, dict):
                _check(item, additional, root, "%s.%s" % (path, key), errors)
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            _check(item, schema["items"], root, "%s[%d]" % (path, index), errors)


def validate(value: Any, schema: Dict[str, Any], root: Optional[Dict[str, Any]] = None,
             path: str = "$") -> List[str]:
    """Return a list of error messages; empty means valid."""
    errors = []  # type: List[str]
    _check(value, schema, root if root is not None else schema, path, errors)
    return errors


def validate_named(value: Any, name: str) -> List[str]:
    """Validate against the shipped schema ``templates/schemas/<name>.schema.json``."""
    schema = load_schema(name)
    return validate(value, schema, schema)
