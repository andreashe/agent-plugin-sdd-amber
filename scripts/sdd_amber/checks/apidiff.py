"""``api-diff``: the API contract file against the document printed by ``apiExportCommand`` (section 8.4).

Compared: paths, methods, parameters (name, location, required), request body and response status codes, and the
schemas' property names, types and required lists, after resolving local ``$ref`` references.
Missing or changed elements fail; additional paths, methods or optional properties in the implementation are
warnings. Limitations: descriptions, examples, security schemes and remote references are not compared;
path parameter names are part of the path string.
"""
from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.checks.result import FAIL, PASS, UNVERIFIED, CheckResult
from sdd_amber.platform.fsio import read_text_lf
from sdd_amber.platform.procs import RunResult, run_command
from sdd_amber.platform.trust import is_trusted

METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace")
CONTRACT_NAMES = ("openapi.json", "openapi.yaml", "openapi.yml")
TIMEOUT = 10 * 60
_MAX_DEPTH = 12


class ContractError(Exception):
    """The contract file cannot be read (``unverified``)."""


def contract_file(bp: Blueprint) -> Optional[Path]:
    folder = bp.behavior_dir / "api"
    for name in CONTRACT_NAMES:
        if (folder / name).is_file():
            return folder / name
    return None


def load_contract(path: Path) -> Dict[str, Any]:
    text = read_text_lf(path)
    if path.suffix == ".json":
        try:
            data = json.loads(text)
        except ValueError as exc:
            raise ContractError("%s is not valid JSON: %s" % (path.name, exc))
    else:
        try:
            yaml = importlib.import_module("yaml")      # optional: the standard library cannot read YAML
        except ImportError:
            raise ContractError("%s is YAML and the optional yaml module is not importable; store the contract as "
                                "openapi.json" % path.name)
        try:
            data = yaml.safe_load(text)
        except Exception as exc:  # the module's own error types differ
            raise ContractError("%s cannot be read as YAML: %s" % (path.name, exc))
    if not isinstance(data, dict):
        raise ContractError("%s does not contain an object" % path.name)
    return data


def operations(document: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """``{"GET /members": operation object}`` with path-level parameters merged into the operation."""
    found = {}  # type: Dict[str, Dict[str, Any]]
    paths = document.get("paths")
    if not isinstance(paths, dict):
        return found
    for path, item in paths.items():
        if not isinstance(item, dict):
            continue
        item = resolve(item, document)
        for method in METHODS:
            operation = item.get(method)
            if isinstance(operation, dict):
                merged = dict(operation)
                merged["__path_parameters"] = item.get("parameters") if isinstance(item.get("parameters"), list) else []
                found["%s %s" % (method.upper(), path)] = merged
    return found


def resolve(node: Any, root: Dict[str, Any], seen: Optional[Set[str]] = None) -> Any:
    """Follow local ``$ref`` (``#/...``) until the node is not a reference. Remote references stay as they are."""
    seen = set(seen or ())
    while isinstance(node, dict) and isinstance(node.get("$ref"), str):
        ref = node["$ref"]
        if not ref.startswith("#/") or ref in seen:
            return node
        seen.add(ref)
        target = root  # type: Any
        for part in ref[2:].split("/"):
            part = part.replace("~1", "/").replace("~0", "~")
            if isinstance(target, dict) and part in target:
                target = target[part]
            else:
                return node
        node = target
    return node


class _Diff:
    def __init__(self, contract: Dict[str, Any], actual: Dict[str, Any]) -> None:
        self.contract = contract
        self.actual = actual
        self.failures = []  # type: List[str]
        self.warnings = []  # type: List[str]
        self.unverified = []  # type: List[str]

    # -- schemas --------------------------------------------------------------------------------------------
    def _schema(self, node: Any, root: Dict[str, Any]) -> Any:
        node = resolve(node, root)
        if isinstance(node, dict) and "allOf" in node and isinstance(node["allOf"], list):
            merged = {key: value for key, value in node.items() if key != "allOf"}  # type: Dict[str, Any]
            properties = dict(merged.get("properties") or {})
            required = list(merged.get("required") or [])
            for part in node["allOf"]:
                part = self._schema(part, root)
                if isinstance(part, dict):
                    properties.update(part.get("properties") or {})
                    required += [r for r in part.get("required") or [] if r not in required]
                    if "type" in part and "type" not in merged:
                        merged["type"] = part["type"]
            if properties:
                merged["properties"] = properties
            if required:
                merged["required"] = required
            return merged
        return node

    def schema(self, expected: Any, found: Any, where: str, depth: int = 0) -> None:
        for label, node in (("contract", expected), ("implementation", found)):
            if isinstance(node, dict) and isinstance(node.get("$ref"), str) and not node["$ref"].startswith("#/"):
                self.unverified.append("%s: remote reference %s in the %s is not compared" % (where, node["$ref"], label))
                return
        expected = self._schema(expected, self.contract)
        found = self._schema(found, self.actual)
        if depth > _MAX_DEPTH or not isinstance(expected, dict):
            return
        if not isinstance(found, dict):
            self.failures.append("%s: the implementation has no schema" % where)
            return
        e_type, f_type = expected.get("type"), found.get("type")
        if e_type is not None and f_type != e_type:
            self.failures.append("%s: type is %s, the contract says %s" % (where, f_type, e_type))
            return
        e_props = expected.get("properties") if isinstance(expected.get("properties"), dict) else {}
        f_props = found.get("properties") if isinstance(found.get("properties"), dict) else {}
        for name, sub in sorted(e_props.items()):
            if name not in f_props:
                self.failures.append("%s: property %s is missing" % (where, name))
            else:
                self.schema(sub, f_props[name], "%s.%s" % (where, name), depth + 1)
        for name in sorted(set(f_props) - set(e_props)):
            required = name in (found.get("required") or [])
            self.warnings.append("%s: the implementation has an additional %s property %s" % (
                where, "required" if required else "optional", name))
        e_req = set(expected.get("required") or [])
        f_req = set(found.get("required") or [])
        for name in sorted(e_req - f_req):
            self.failures.append("%s: property %s is required by the contract but optional in the implementation" % (
                where, name))
        for name in sorted((f_req - e_req) & set(e_props)):
            self.failures.append("%s: property %s is optional in the contract but required in the implementation" % (
                where, name))
        if "items" in expected:
            if "items" not in found:
                self.failures.append("%s: items schema is missing" % where)
            else:
                self.schema(expected["items"], found["items"], where + "[]", depth + 1)
        for keyword in ("oneOf", "anyOf"):
            if isinstance(expected.get(keyword), list):
                other = found.get(keyword)
                if not isinstance(other, list) or len(other) != len(expected[keyword]):
                    self.failures.append("%s: %s alternatives differ" % (where, keyword))
                else:
                    for index, sub in enumerate(expected[keyword]):
                        self.schema(sub, other[index], "%s.%s[%d]" % (where, keyword, index), depth + 1)

    # -- operations -----------------------------------------------------------------------------------------
    def _parameters(self, operation: Dict[str, Any], root: Dict[str, Any]) -> Dict[Tuple[str, str], Dict[str, Any]]:
        merged = {}  # type: Dict[Tuple[str, str], Dict[str, Any]]
        for source in (operation.get("__path_parameters") or [], operation.get("parameters") or []):
            for item in source:
                item = resolve(item, root)
                if isinstance(item, dict) and "name" in item and "in" in item:
                    merged[(str(item["in"]), str(item["name"]))] = item
        return merged

    def _content(self, node: Any, root: Dict[str, Any]) -> Dict[str, Any]:
        node = resolve(node, root)
        content = node.get("content") if isinstance(node, dict) else None
        return content if isinstance(content, dict) else {}

    def operation(self, key: str, expected: Dict[str, Any], found: Dict[str, Any]) -> List[str]:
        before = len(self.failures)
        e_params = self._parameters(expected, self.contract)
        f_params = self._parameters(found, self.actual)
        for ident, param in sorted(e_params.items()):
            other = f_params.get(ident)
            where = "%s parameter %s (%s)" % (key, ident[1], ident[0])
            if other is None:
                self.failures.append("%s: missing" % where)
                continue
            if bool(param.get("required")) != bool(other.get("required")):
                self.failures.append("%s: required is %s, the contract says %s" % (
                    where, bool(other.get("required")), bool(param.get("required"))))
            if "schema" in param:
                self.schema(param["schema"], other.get("schema"), where)
        for ident, param in sorted(f_params.items()):
            if ident not in e_params:
                self.warnings.append("%s: the implementation has an additional %s parameter %s (%s)" % (
                    key, "required" if param.get("required") else "optional", ident[1], ident[0]))
        e_body = resolve(expected.get("requestBody"), self.contract) if expected.get("requestBody") else None
        f_body = resolve(found.get("requestBody"), self.actual) if found.get("requestBody") else None
        if e_body is not None:
            if f_body is None:
                self.failures.append("%s: request body is missing" % key)
            else:
                if bool(e_body.get("required")) != bool(f_body.get("required")):
                    self.failures.append("%s: request body required flag differs" % key)
                self._media("%s request body" % key, self._content(e_body, self.contract),
                            self._content(f_body, self.actual))
        elif f_body is not None and f_body.get("required"):
            self.failures.append("%s: the implementation requires a request body the contract does not have" % key)
        e_resp = expected.get("responses") if isinstance(expected.get("responses"), dict) else {}
        f_resp = found.get("responses") if isinstance(found.get("responses"), dict) else {}
        for code, response in sorted(e_resp.items(), key=lambda kv: str(kv[0])):
            if str(code) not in {str(c) for c in f_resp}:
                self.failures.append("%s: response %s is missing" % (key, code))
                continue
            other = next(v for c, v in f_resp.items() if str(c) == str(code))
            self._media("%s response %s" % (key, code), self._content(response, self.contract),
                        self._content(other, self.actual))
        for code in sorted(str(c) for c in f_resp):
            if code not in {str(c) for c in e_resp}:
                self.warnings.append("%s: the implementation has an additional response %s" % (key, code))
        return self.failures[before:]

    def _media(self, where: str, expected: Dict[str, Any], found: Dict[str, Any]) -> None:
        for media, item in sorted(expected.items()):
            if media not in found:
                self.failures.append("%s: media type %s is missing" % (where, media))
                continue
            if isinstance(item, dict) and "schema" in item:
                other = found[media].get("schema") if isinstance(found[media], dict) else None
                self.schema(item["schema"], other, "%s (%s)" % (where, media))


def compare_documents(contract: Dict[str, Any], actual: Dict[str, Any], result: Optional[CheckResult] = None
                      ) -> CheckResult:
    """Compare two OpenAPI documents; items are ``api:<METHOD> <path>`` for every operation of the contract."""
    result = result or CheckResult("api-diff")
    diff = _Diff(contract, actual)
    expected_ops = operations(contract)
    found_ops = operations(actual)
    for key in sorted(expected_ops, key=lambda k: (k.split(" ", 1)[1], k)):
        if key not in found_ops:
            path = key.split(" ", 1)[1]
            reason = "path %s is missing" % path if path not in (actual.get("paths") or {}) else "method is missing"
            result.add("api:" + key, FAIL, reason)
            diff.failures.append("%s: %s" % (key, reason))
            continue
        before_unverified = len(diff.unverified)
        failures = diff.operation(key, expected_ops[key], found_ops[key])
        if failures:
            result.add("api:" + key, FAIL, "; ".join(failures[:5]) + (" ..." if len(failures) > 5 else ""))
        elif len(diff.unverified) > before_unverified:
            result.add("api:" + key, UNVERIFIED, "; ".join(diff.unverified[before_unverified:][:3]))
        else:
            result.add("api:" + key, PASS, "")
    for key in sorted(set(found_ops) - set(expected_ops)):
        diff.warnings.append("%s: additional operation in the implementation" % key)
    result.warnings.extend(diff.warnings)
    return result


def mentions_rest(bp: Blueprint) -> bool:
    spec = bp.specs.get("api")
    if spec is None:
        return False
    import re
    pattern = re.compile(r"\b(REST|HTTP|endpoint|OpenAPI|GET|POST|PUT|DELETE)\b")
    return any(pattern.search(entry.text) for entry in spec.entries if entry.status != "removed")


def run(bp: Blueprint, check_trust: bool = True, runner: Callable[..., RunResult] = run_command) -> CheckResult:
    """Run ``api-diff``. Unverified without ``apiExportCommand``, without a contract while ``api`` has REST rules,
    when the command is not trusted or the contract is YAML that cannot be read."""
    result = CheckResult("api-diff")
    path = contract_file(bp)
    if path is None:
        if mentions_rest(bp):
            return result.unverified_all("api has rules about REST but there is no behavior/api/openapi.json")
        result.extra["applicable"] = False
        return result
    result.extra["contract"] = bp.rel(path)
    result.extra["applicable"] = True
    try:
        contract = load_contract(path)
    except ContractError as exc:
        return result.unverified_all(str(exc))
    command = bp.config.get("apiExportCommand")
    if not command:
        return result.unverified_all("no apiExportCommand configured")
    if check_trust and not is_trusted(bp.root, bp.config):
        return result.unverified_all("project commands are not trusted (run: sdd-amber trust)")
    outcome = runner(command, cwd=str(bp.root), timeout=TIMEOUT)
    if outcome.timed_out:
        return result.unverified_all("apiExportCommand timed out")
    if outcome.exit_code is None:
        return result.unverified_all("apiExportCommand could not run: %s" % (outcome.error or "unknown error"))
    if outcome.exit_code != 0:
        result.add("apiExportCommand", FAIL, "exited with %s: %s" % (
            outcome.exit_code, (outcome.stderr or outcome.stdout).strip().replace("\n", " ")[:200]))
        return result
    try:
        actual = json.loads(outcome.stdout)
    except ValueError as exc:
        result.add("apiExportCommand", FAIL, "did not print a JSON document: %s" % exc)
        return result
    if not isinstance(actual, dict):
        result.add("apiExportCommand", FAIL, "did not print a JSON object")
        return result
    return compare_documents(contract, actual, result)
