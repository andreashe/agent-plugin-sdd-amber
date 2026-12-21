"""Checks: fingerprint, lock-tests, golden, api-diff and progress (rebuild-progress.md) with all three results."""
import copy
import json
import sys
import types
import unittest
from unittest import mock

from helpers import DASH, ProjectTestCase, read, rule, run_cli, write

from sdd_amber.blueprint import golden as golden_parse
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.checks import apidiff, fingerprint, golden, locktests, progress
from sdd_amber.machine import validator
from sdd_amber.platform import trust as trust_mod

PY = sys.executable


class CheckBase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees", "members"))

    def bp(self):
        return Blueprint(self.root)

    def configure(self, trusted=True, **values):
        data = self.config()
        data.update(values)
        self.save_config(data)
        if trusted:
            trust_mod.store_trust(self.root, data)

    def check(self, *args, expect=0):
        code, out, err = run_cli(list(args) + ["--json"], self.root)
        self.assertEqual(code, expect, err or out)
        doc = json.loads(out)
        return doc

    def states(self, doc):
        return {item["id"]: item["state"] for item in doc["items"]}


# --- fingerprint -------------------------------------------------------------------------------------------------

class FingerprintTests(CheckBase):
    def setUp(self):
        super().setUp()
        self.configure(testPaths=["tests/**"], rebuild={"maxAttempts": 3, "protectedPaths": ["pytest.ini"]})
        self.set_spec("fees", rules=[rule("fees-1"), rule("fees-2")])
        self.set_spec("members", rules=[rule("members-1")])
        write(self.root / "tests" / "test_fees.py", '"""[fees-1] a [fees-2] b"""\n')
        write(self.root / "tests" / "test_members.py", '"""[members-1] c"""\n')
        write(self.root / "tests" / "helpers_only.py", "# no tag\n")
        write(self.root / "pytest.ini", "[pytest]\n")

    def store(self, area):
        return self.check("fingerprint", "--store", area)

    def verify(self, expect=0):
        return self.check("fingerprint", "--verify", expect=expect)

    def test_store_and_verify(self):
        """[api-31] Hashes of the test files of an area are stored per area and verified."""
        doc = self.store("fees")
        self.assertEqual(doc["files"], ["tests/test_fees.py"])
        self.store("members")
        result = self.verify()
        self.assertEqual(validator.validate_named(result, "check-result"), [])
        self.assertEqual(result["result"], "pass")
        self.assertEqual(self.states(result), {"tests/test_fees.py": "pass", "tests/test_members.py": "pass"})
        stored = json.loads(read(self.root / ".amber" / ".state" / "fingerprints.json"))
        self.assertEqual(sorted(stored["areas"]), ["fees", "members"])

    def test_changed_deleted_and_added_files(self):
        """[api-31] A changed or deleted test file fails; with locked globs an added file fails too."""
        self.store("fees")
        self.store("members")
        write(self.root / "tests" / "test_fees.py", '"""[fees-1] a [fees-2] b changed"""\n')
        (self.root / "tests" / "test_members.py").unlink()
        write(self.root / ".amber" / ".lock-tests", "")          # empty: locks everything under testPaths
        write(self.root / "tests" / "test_new.py", "new\n")
        result = self.verify(expect=1)
        kinds = {item["id"]: item["kind"] for item in result["items"]}
        self.assertEqual(kinds["tests/test_fees.py"], "changed")
        self.assertEqual(kinds["tests/test_members.py"], "deleted")
        self.assertEqual(kinds["tests/test_new.py"], "added")
        self.assertEqual(kinds["tests/helpers_only.py"], "added")

    def test_added_files_only_count_for_locked_globs(self):
        """[api-31] Without a lock file an added test file is no alarm."""
        self.store("fees")
        write(self.root / "tests" / "test_new.py", "new\n")
        self.assertEqual(self.verify()["result"], "pass")
        write(self.root / ".amber" / ".lock-tests", "tests/test_other_*.py\n")
        write(self.root / "tests" / "test_other_x.py", "x\n")
        result = self.verify(expect=1)
        self.assertEqual([i["id"] for i in result["items"] if i["state"] == "fail"], ["tests/test_other_x.py"])

    def test_unverified_without_a_store(self):
        """[api-31][api-37] Nothing stored yet is unverified (exit 3), never a pass."""
        result = self.verify(expect=3)
        self.assertEqual(result["result"], "unverified")
        self.assertIn("no fingerprint stored", result["reason"])

    def test_store_needs_tagged_tests(self):
        """[api-31] An area without a tagged test file cannot be stored."""
        self.set_spec("members", rules=[rule("members-1")])
        (self.root / "tests" / "test_members.py").unlink()
        code, out, err = run_cli(["fingerprint", "--store", "members", "--json"], self.root)
        self.assertEqual((code, json.loads(out)["error"]["code"]), (1, "no-test-files"))
        code, out, err = run_cli(["fingerprint", "--store", "nope", "--json"], self.root)
        self.assertEqual(code, 1)

    def test_line_endings_do_not_matter(self):
        """[api-31] A checkout with other line endings still matches."""
        write(self.root / "tests" / "test_fees.py", '"""[fees-1] a"""\nsecond line\n')
        self.store("fees")
        write(self.root / "tests" / "test_fees.py", '"""[fees-1] a"""\nsecond line\n', newline="\r\n")
        self.assertEqual(self.verify()["result"], "pass")

    def test_protected_files_and_test_settings(self):
        """[api-31] Protected files and the test-related amber.json keys are stored and verified."""
        self.store("fees")
        doc = self.check("fingerprint", "--store-protected")
        self.assertEqual(doc["files"], ["pytest.ini"])
        self.assertEqual(self.verify()["result"], "pass")
        write(self.root / "pytest.ini", "[pytest]\naddopts = -k nothing\n")
        result = self.verify(expect=1)
        self.assertEqual(self.states(result)["pytest.ini"], "fail")
        write(self.root / "pytest.ini", "[pytest]\n")
        self.configure(testPaths=["tests/**", "more/**"])
        result = self.verify(expect=1)
        self.assertEqual(self.states(result)["amber.json"], "fail")


# --- lock-tests --------------------------------------------------------------------------------------------------

class LockTests(CheckBase):
    def test_on_and_off(self):
        """[hooks-48] lock-tests on creates the empty lock file, off removes it; both are idempotent."""
        path = self.root / ".amber" / ".lock-tests"
        doc = self.check("lock-tests", "on")
        self.assertEqual((path.read_text(encoding="utf-8"), doc["state"]), ("", "on"))
        self.check("lock-tests", "on")
        write(path, "tests/a.py\n")
        self.check("lock-tests", "on")
        self.assertEqual(read(path), "tests/a.py\n")
        self.check("lock-tests", "off")
        self.assertFalse(path.exists())
        self.check("lock-tests", "off")

    def test_off_is_refused_during_a_rebuild(self):
        """[hooks-48] Unlocking is refused while a rebuild is in progress, and allowed when it is done."""
        path = self.root / ".amber" / ".lock-tests"
        write(path, "")
        for state in ("running", "paused", "blocked"):
            write(self.root / ".amber" / "rebuild-state.json", json.dumps({"state": state}))
            code, out, err = run_cli(["lock-tests", "off", "--json"], self.root)
            self.assertEqual((code, json.loads(out)["error"]["code"]), (1, "rebuild-running"), state)
            self.assertTrue(path.exists())
        write(self.root / ".amber" / "rebuild-state.json", json.dumps({"state": "done"}))
        self.check("lock-tests", "off")
        self.assertFalse(path.exists())
        self.assertIsNone(locktests.rebuild_in_progress(self.root))


# --- golden ------------------------------------------------------------------------------------------------------

ADAPTER = '''import json, sys
case, actual = sys.argv[1], sys.argv[2]
data = json.load(open(case + "/case.json"))
if data.get("args", {}).get("fail"):
    sys.stderr.write("adapter broke")
    sys.exit(4)
text = open(case + "/" + data["input"], "rb").read()
mode = data.get("args", {}).get("mode", "upper")
if mode == "crlf":
    text = text.upper().replace(b"\\n", b"\\r\\n")
elif mode == "reorder":
    text = json.dumps({"b": 2, "a": 1}, indent=4).encode()
elif mode == "nothing":
    sys.exit(0)
else:
    text = text.upper()
open(actual, "wb").write(text)
'''


class GoldenTests(CheckBase):
    def setUp(self):
        super().setUp()
        write(self.root / "adapter.py", ADAPTER)
        self.cases = self.root / ".amber" / "behavior" / "fees" / "examples"

    def case(self, name, expected, compare="bytes", args=None, input_text="abc\nxyz\n", **extra):
        folder = self.cases / name
        meta = {"description": name, "rules": ["fees-1"], "input": "input.txt", "expected": "expected.txt",
                "compare": compare, "args": args or {}}
        meta.update(extra)
        write(folder / "case.json", json.dumps(meta))
        write(folder / "input.txt", input_text)
        write(folder / "expected.txt", expected)
        return folder

    def adapter(self, trusted=True):
        self.configure(trusted=trusted, goldenCommand=[PY, "adapter.py", "{case}", "{actual}"])

    def test_pass_fail_with_the_adapter(self):
        """[api-36] Every case runs through goldenCommand with {case} and {actual} and is compared with the expected file."""
        self.case("good", "ABC\nXYZ\n")
        self.case("wrong", "ABC\nxyz\n")
        self.case("adapter-fails", "x", args={"fail": True})
        self.case("no-output", "x", args={"mode": "nothing"})
        self.adapter()
        doc = self.check("golden", expect=1)
        self.assertEqual(validator.validate_named(doc, "check-result"), [])
        self.assertEqual(self.states(doc), {"golden:fees/good": "pass", "golden:fees/wrong": "fail",
                                            "golden:fees/adapter-fails": "fail", "golden:fees/no-output": "fail"})
        details = {i["id"]: i["detail"] for i in doc["items"]}
        self.assertIn("adapter exited with 4", details["golden:fees/adapter-fails"])
        self.assertIn("adapter broke", details["golden:fees/adapter-fails"])
        self.assertIn("wrote no output", details["golden:fees/no-output"])

    def test_all_pass(self):
        """[api-36] When every case matches the result is pass (exit 0)."""
        self.case("good", "ABC\nXYZ\n")
        self.adapter()
        self.assertEqual(self.check("golden")["result"], "pass")

    def test_compare_modes(self):
        """[api-36][data-91] bytes compares exactly, text ignores line endings, json ignores key order and whitespace."""
        self.case("bytes-mode", "ABC\r\nXYZ\r\n", compare="bytes", args={"mode": "crlf"})
        self.case("text-mode", "ABC\nXYZ\n", compare="text", args={"mode": "crlf"})
        self.case("json-mode", '{"a":1,"b":2}', compare="json", args={"mode": "reorder"})
        self.case("bytes-json", '{"a":1,"b":2}', compare="bytes", args={"mode": "reorder"})
        self.adapter()
        states = self.states(self.check("golden", expect=1))
        self.assertEqual(states["golden:fees/bytes-mode"], "pass")
        self.assertEqual(states["golden:fees/text-mode"], "pass")
        self.assertEqual(states["golden:fees/json-mode"], "pass")
        self.assertEqual(states["golden:fees/bytes-json"], "fail")
        self.case("text-differs", "ABC\nXYZ", compare="text", args={"mode": "crlf"})
        self.assertEqual(self.states(self.check("golden", expect=1))["golden:fees/text-differs"], "fail")

    def test_unverified_without_an_adapter(self):
        """[api-36] Without goldenCommand every case is unverified (exit 3)."""
        self.case("good", "ABC\nXYZ\n")
        doc = self.check("golden", expect=3)
        self.assertEqual(doc["result"], "unverified")
        self.assertEqual(self.states(doc), {"golden:fees/good": "unverified"})

    def test_unverified_when_not_trusted(self):
        """[api-18] An adapter that is not trusted is not run: the cases are unverified."""
        self.case("good", "ABC\nXYZ\n")
        self.adapter(trusted=False)
        doc = self.check("golden", expect=3)
        self.assertIn("not trusted", doc["items"][0]["detail"])
        self.assertFalse((self.root / "made.txt").exists())

    def test_missing_files_fail_and_area_filter(self):
        """[data-92] A case that names a missing file fails; --area and --case select cases."""
        folder = self.case("good", "ABC\nXYZ\n")
        (folder / "expected.txt").unlink()
        self.adapter()
        doc = self.check("golden", expect=1)
        self.assertIn("does not exist", doc["items"][0]["detail"])
        self.assertEqual(self.check("golden", "--area", "members")["items"], [])
        self.assertEqual(len(self.check("golden", "--case", "good", expect=1)["items"]), 1)

    def test_validate_checks_case_json(self):
        """[data-92] validate reports unsafe paths as errors and unknown rules as warnings."""
        self.set_spec("fees", rules=[rule("fees-1")])
        self.case("good", "ABC\nXYZ\n")
        self.reindex()
        code, errors, warnings, _ = self.validate_codes()
        self.assertNotIn("golden-case", errors)
        self.assertNotIn("golden-rule", warnings)
        escapes = self.case("escapes", "x")
        meta = json.loads(read(escapes / "case.json"))
        meta["expected"] = "../../../amber.json"
        write(escapes / "case.json", json.dumps(meta))
        self.case("stranger", "x", rules=["fees-99"])
        code, errors, warnings, doc = self.validate_codes()
        self.assertEqual(errors.count("golden-case"), 1)
        self.assertEqual(warnings.count("golden-rule"), 1)
        self.assertIn("inside the case folder", [e["message"] for e in doc["errors"] if e["code"] == "golden-case"][0])
        self.assertEqual(golden_parse.unknown_rules(self.cases / "good", ["fees-1"]), [])


# --- api-diff ----------------------------------------------------------------------------------------------------

CONTRACT = {
    "openapi": "3.0.0", "info": {"title": "Club", "version": "1"},
    "paths": {
        "/members": {
            "get": {"parameters": [{"name": "page", "in": "query", "required": False, "schema": {"type": "integer"}}],
                    "responses": {"200": {"description": "ok", "content": {"application/json": {
                        "schema": {"type": "array", "items": {"$ref": "#/components/schemas/Member"}}}}}}},
            "post": {"requestBody": {"required": True, "content": {"application/json": {
                "schema": {"$ref": "#/components/schemas/Member"}}}},
                     "responses": {"201": {"description": "created"}, "400": {"description": "bad"}}}},
        "/members/{id}": {"parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                          "get": {"responses": {"200": {"description": "ok", "content": {"application/json": {
                              "schema": {"$ref": "#/components/schemas/Member"}}}}}}}},
    "components": {"schemas": {"Member": {"type": "object", "required": ["name"], "properties": {
        "name": {"type": "string"}, "fee": {"type": "number"}}}}}}

EXPORTER = "import json, sys\nsys.stdout.write(open(sys.argv[1], encoding='utf-8').read())\n"


class ApiDiffTests(CheckBase):
    def setUp(self):
        super().setUp()
        self.contract_path = self.root / ".amber" / "behavior" / "api" / "openapi.json"
        write(self.contract_path, json.dumps(CONTRACT))
        write(self.root / "export.py", EXPORTER)
        write(self.root / "actual.json", json.dumps(CONTRACT))
        self.configure(apiExportCommand=[PY, "export.py", "actual.json"])

    def actual(self, mutate):
        document = copy.deepcopy(CONTRACT)
        mutate(document)
        write(self.root / "actual.json", json.dumps(document))

    def run_diff(self, expect):
        doc = self.check("api-diff", expect=expect)
        self.assertEqual(validator.validate_named(doc, "check-result"), [])
        return doc

    def test_identical_passes_and_lists_operations(self):
        """[api-37] An identical export passes; every contract operation is an item api:<METHOD> <path>."""
        doc = self.run_diff(0)
        self.assertEqual(doc["result"], "pass")
        self.assertEqual(sorted(self.states(doc)), ["api:GET /members", "api:GET /members/{id}", "api:POST /members"])

    def test_additions_are_warnings(self):
        """[api-37] Additional paths, methods and optional properties are warnings, not failures."""
        def add(document):
            document["paths"]["/extra"] = {"get": {"responses": {"200": {"description": "x"}}}}
            document["paths"]["/members"]["delete"] = {"responses": {"204": {"description": "x"}}}
            document["components"]["schemas"]["Member"]["properties"]["nickname"] = {"type": "string"}
            document["paths"]["/members"]["get"]["parameters"].append({"name": "sort", "in": "query"})
        self.actual(add)
        doc = self.run_diff(0)
        self.assertEqual(doc["result"], "pass")
        joined = " | ".join(doc["warnings"])
        for text in ("GET /extra", "DELETE /members", "nickname", "sort"):
            self.assertIn(text, joined)

    def test_missing_and_changed_elements_fail(self):
        """[api-37] Missing paths, methods, parameters, responses, properties and changed types or required lists fail."""
        mutations = {
            "path": (lambda d: d["paths"].pop("/members/{id}"), "api:GET /members/{id}", "path"),
            "method": (lambda d: d["paths"]["/members"].pop("post"), "api:POST /members", "method"),
            "parameter": (lambda d: d["paths"]["/members"]["get"].pop("parameters"), "api:GET /members", "page"),
            "required-flag": (lambda d: d["paths"]["/members"]["get"]["parameters"][0].update(required=True),
                              "api:GET /members", "required"),
            "response": (lambda d: d["paths"]["/members"]["post"]["responses"].pop("400"), "api:POST /members", "400"),
            "property": (lambda d: d["components"]["schemas"]["Member"]["properties"].pop("fee"), "api:POST /members", "fee"),
            "type": (lambda d: d["components"]["schemas"]["Member"]["properties"]["fee"].update(type="string"),
                     "api:POST /members", "type"),
            "required-list": (lambda d: d["components"]["schemas"]["Member"].update(required=[]), "api:POST /members",
                              "required"),
            "request-body": (lambda d: d["paths"]["/members"]["post"].pop("requestBody"), "api:POST /members", "request body"),
        }
        for label, (mutate, item, text) in mutations.items():
            self.actual(mutate)
            doc = self.run_diff(1)
            self.assertEqual(doc["result"], "fail", label)
            self.assertEqual(self.states(doc)[item], "fail", label)
            self.assertIn(text, [i for i in doc["items"] if i["id"] == item][0]["detail"], label)

    def test_local_refs_are_resolved_on_both_sides(self):
        """[api-37] Local $ref references are resolved: an inlined schema equals the referenced one."""
        def inline(document):
            member = document["components"]["schemas"].pop("Member")
            text = json.dumps(document).replace(json.dumps({"$ref": "#/components/schemas/Member"}), json.dumps(member))
            document.clear()
            document.update(json.loads(text))
        self.actual(inline)
        self.assertEqual(self.run_diff(0)["result"], "pass")

    def test_unverified_cases(self):
        """[api-37][api-38] No adapter, an untrusted command, no contract with REST rules, or YAML that cannot be read are unverified."""
        self.configure(apiExportCommand=None)
        doc = self.run_diff(3)
        self.assertEqual((doc["result"], doc["reason"]), ("unverified", "no apiExportCommand configured"))
        self.configure(trusted=False, apiExportCommand=[PY, "export.py", "actual.json"])
        self.assertIn("not trusted", self.run_diff(3)["reason"])
        self.configure(apiExportCommand=[PY, "export.py", "actual.json"])
        self.contract_path.unlink()
        self.assertEqual(self.run_diff(0)["result"], "pass")          # no contract and no REST rules: nothing to check
        self.set_spec("api", rules=[rule("api-1", "GET /members lists the members over REST.")])
        self.assertIn("no behavior/api/openapi.json", self.run_diff(3)["reason"])
        write(self.root / ".amber" / "behavior" / "api" / "openapi.yaml", "openapi: 3.0.0\n")
        with mock.patch.dict(sys.modules, {"yaml": None}):          # the optional module is not importable
            self.assertIn("yaml", self.run_diff(3)["reason"].lower())

    def test_yaml_contract_with_the_optional_module(self):
        """[api-37] A YAML contract is compared when the optional yaml module is importable."""
        self.contract_path.unlink()
        write(self.root / ".amber" / "behavior" / "api" / "openapi.yaml", json.dumps(CONTRACT))
        fake = types.ModuleType("yaml")
        fake.safe_load = json.loads
        with mock.patch.dict(sys.modules, {"yaml": fake}):
            self.assertEqual(self.run_diff(0)["result"], "pass")

    def test_failing_export_command(self):
        """[api-37] An export command that exits non-zero or prints no JSON fails the check."""
        self.configure(apiExportCommand=[PY, "-c", "import sys; sys.exit(5)"])
        self.assertEqual(self.run_diff(1)["items"][0]["id"], "apiExportCommand")
        self.configure(apiExportCommand=[PY, "-c", "print('not json')"])
        self.assertIn("JSON", self.run_diff(1)["items"][0]["detail"])


# --- progress ------------------------------------------------------------------------------------------------------

RUNNER = '''import json, os, sys
os.makedirs("reports", exist_ok=True)
status = json.load(open("status.json"))
cases = []
for name, state in status.items():
    body = {"failed": "<failure message='x'/>", "skipped": "<skipped/>"}.get(state, "")
    cases.append("<testcase classname='t' name='test %s'>%s</testcase>" % (name, body))
open("reports/junit.xml", "w").write("<testsuite>%s</testsuite>" % "".join(cases))
'''


class ProgressTests(CheckBase):
    def setUp(self):
        super().setUp()
        self.set_spec("fees", rules=[rule("fees-1", status="implemented"), rule("fees-2", verify="review"),
                                     rule("fees-3"), rule("fees-4", status="removed", since="1.0.0", decision="D00001")],
                      fixed=[rule("fees-F1")])
        self.set_spec("members", rules=[rule("members-1")])
        self.set_spec("design", rules=[rule("design-1", verify="review")])
        self.set_spec("tech", rules=[rule("tech-1")])
        write(self.root / ".amber" / "behavior" / "api" / "openapi.json", json.dumps(CONTRACT))
        folder = self.root / ".amber" / "behavior" / "fees" / "examples" / "basic"
        write(folder / "case.json", json.dumps({"description": "d", "rules": ["fees-1"], "expected": "e.txt"}))
        write(folder / "e.txt", "x")
        write(self.root / ".amber" / "rebuild.md", "# Rebuild configuration\n\n## Layers\nbehavior:          keep (always)\n"
              "layers/design:     keep\nlayers/tech:       free\n\n## Options\nsource: x\n\n## Build order\n"
              "1. data\n2. fees\n3. api\n")
        write(self.root / "runner.py", RUNNER)
        self.set_tests({"[fees-1]": "passed", "[fees-3]": "failed", "[fees-F1]": "passed", "[members-1]": "passed",
                        "[design-1]": "passed"})
        self.configure(testPaths=["tests/**"], testCommand=[PY, "runner.py"],
                       testReport={"format": "junit", "path": "reports/junit.xml"})

    def set_tests(self, mapping):
        write(self.root / "status.json", json.dumps({"%s title" % key: value for key, value in mapping.items()}))
        write(self.root / "tests" / "test_x.py", "".join('# %s\n' % key for key in mapping))

    def items(self):
        return {item.id: item for item in progress.read_items(self.root)}

    def test_generate_lists_everything_with_check_types(self):
        """[rebuild-13][api-32] The checklist holds every non-removed rule and fixed requirement of the areas in build order, API operations, golden cases and kept layers."""
        doc = self.check("progress", "--generate")
        self.assertEqual(doc["ticked"], 0)
        items = self.items()
        self.assertEqual([i for i in items if i.startswith("fees-")], ["fees-1", "fees-2", "fees-3", "fees-F1"])
        self.assertNotIn("fees-4", items)                          # removed
        self.assertEqual(items["golden:fees/basic"].kind, "golden")
        self.assertEqual(items["api:GET /members"].kind, "contract")
        self.assertEqual(items["fees-2"].kind, "review")
        self.assertIn("design-1", items)                           # layer set to keep
        self.assertNotIn("tech-1", items)                          # layer set to free
        self.assertTrue(all(not item.ticked for item in items.values()))
        text = read(self.root / ".amber" / "rebuild-progress.md")
        self.assertIn("## Area `fees`", text)
        self.assertIn("- [ ] `fees-1` \u2014 test", text)
        order = [line for line in text.split("\n") if line.startswith("## ")]
        self.assertLess(order.index("## Area `fees`"), order.index("## Area `api`"))     # build order: fees before api
        self.assertIn("members", text.split("Not in the build order")[1].split("\n")[0])   # added at the end, noted

    def test_ticks_only_on_passing_tagged_tests(self):
        """[api-32] A box is ticked only when all tests tagged with the rule pass; failing and skipped tests do not tick."""
        self.set_tests({"[fees-1]": "passed", "[fees-3]": "failed", "[fees-F1]": "skipped", "[members-1]": "passed"})
        doc = self.check("progress", expect=1)
        self.assertEqual(sorted(doc["newlyTicked"]), ["fees-1", "members-1"])
        items = self.items()
        self.assertTrue(items["fees-1"].ticked and items["members-1"].ticked)
        self.assertFalse(items["fees-3"].ticked or items["fees-F1"].ticked)
        failing = self.states(doc)
        self.assertEqual((failing["fees-3"], failing["fees-F1"], failing["fees-1"]), ("fail", "fail", "pass"))
        self.assertEqual(validator.validate_named(doc, "check-result"), [])

    def test_all_green_passes_and_regressions_untick(self):
        """[api-32] When every test item is ticked the verification passes; a test that fails later is unticked."""
        self.set_tests({"[fees-1]": "passed", "[fees-3]": "passed", "[fees-F1]": "passed", "[members-1]": "passed"})
        doc = self.check("progress")
        self.assertEqual(doc["result"], "pass")
        self.assertEqual(self.check("progress", "--verify")["result"], "pass")
        self.set_tests({"[fees-1]": "failed", "[fees-3]": "passed", "[fees-F1]": "passed", "[members-1]": "passed"})
        doc = self.check("progress", expect=1)
        self.assertEqual(doc["unticked"], ["fees-1"])
        self.assertFalse(self.items()["fees-1"].ticked)

    def test_verify_fails_on_an_unticked_test_item(self):
        """[api-32] --verify fails while any test item is unticked and reads only the file."""
        self.check("progress", "--generate")
        doc = self.check("progress", "--verify", expect=1)
        self.assertIn("fees-1", [i["id"] for i in doc["items"] if i["state"] == "fail"])
        self.assertNotIn("fees-2", [i["id"] for i in doc["items"]])          # review items are not test items

    def test_verify_without_a_file_is_unverified(self):
        """[api-32] No checklist yet: unverified (exit 3)."""
        self.assertEqual(self.check("progress", "--verify", expect=3)["result"], "unverified")

    def test_untrusted_tests_are_unverified(self):
        """[api-32][api-18] When the tests cannot be run nothing is ticked and the result is unverified."""
        self.configure(trusted=False, testCommand=[PY, "runner.py", "changed"])
        doc = self.check("progress", expect=3)
        self.assertEqual(doc["result"], "unverified")
        self.assertIn("not trusted", doc["reason"])
        self.assertTrue(all(not item.ticked for item in self.items().values()))

    def test_ticks_survive_regeneration_and_library_ticks(self):
        """[rebuild-13] Regeneration keeps ticks; tick(ids) ticks review, contract and golden items (library for the gates)."""
        self.check("progress", "--generate")
        bp = self.bp()
        result = progress.tick(bp, ids=["fees-2", "golden:fees/basic", "api:GET /members"])
        self.assertEqual(result["ticked"], ["api:GET /members", "fees-2", "golden:fees/basic"])
        self.check("progress", "--generate")
        self.assertTrue(self.items()["fees-2"].ticked)
        progress.tick(bp, ids=["fees-2"], untick=True)
        self.assertFalse(self.items()["fees-2"].ticked)
        self.assertIn("unknown", progress.tick(bp, ids=["nope-1"])["unverified"])
        self.assertEqual(progress.verify(bp).result, "fail")


if __name__ == "__main__":
    unittest.main()
