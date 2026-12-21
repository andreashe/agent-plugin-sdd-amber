"""Machine interface helpers: JSON form, references, schema validator, change log, last-run files."""
import json
import unittest

from helpers import ProjectTestCase, run_cli, write

from sdd_amber.machine import jsonio, lastrun, log, refs, validator
from sdd_amber.platform.fsio import read_text_lf


class JsonFormTests(unittest.TestCase):
    def test_error_document(self):
        """[api-12][api-F3] The error document has schema, schemaVersion and error with code, message and ref."""
        doc = jsonio.error_document("no-blueprint", "no blueprint found", "file:x")
        self.assertEqual(list(doc), ["schema", "schemaVersion", "error"])
        self.assertEqual(doc["schema"], "sdd-amber/error")
        self.assertEqual(doc["schemaVersion"], 1)
        self.assertEqual(list(doc["error"]), ["code", "message", "ref"])
        self.assertEqual(validator.validate_named(doc, "error"), [])
        self.assertIsNone(jsonio.error_document("x", "y")["error"]["ref"])

    def test_document_starts_with_schema(self):
        """[api-38] Every document starts with schema and schemaVersion."""
        doc = jsonio.document("status", {"a": 1})
        self.assertEqual(list(doc)[:2], ["schema", "schemaVersion"])
        self.assertEqual(doc["schema"], "sdd-amber/status")

    def test_output_form(self):
        """[api-40] JSON is UTF-8, two-space indented, ends with a newline and timestamps carry an offset."""
        text = jsonio.dumps({"b": "\u00e4", "a": [1]})
        self.assertTrue(text.endswith("}\n"))
        self.assertIn('\n  "b": "\u00e4"', text)
        self.assertEqual(list(json.loads(text)), ["b", "a"])  # insertion order is the fixed order
        stamp = jsonio.now_iso()
        self.assertRegex(stamp, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")

    def test_order_keys(self):
        """[api-40] Fixed key order puts the named keys first and keeps the rest."""
        ordered = jsonio.order_keys({"z": 1, "b": 2, "a": 3}, ["a", "b"])
        self.assertEqual(list(ordered), ["a", "b", "z"])


class ReferenceTests(unittest.TestCase):
    def test_reference_kinds(self):
        """[api-44] Reference strings of every kind parse and unknown kinds are rejected."""
        for ref in ("area:fees", "layer:tech", "rule:fees-7", "rule:fees-F1", "rationale:fees-7", "decision:D00003",
                    "event:E00002", "req:E00002.R1", "question:Q7", "comparison:A00001",
                    "finding:extract-fees-02.md#F-fees-02-014", "golden:fees/bank-export-basic",
                    "file:.amber/behavior/fees/spec.md"):
            kind, ident = refs.parse(ref)
            self.assertEqual(refs.make(kind, ident), ref)
        with self.assertRaises(refs.RefError):
            refs.parse("thing:x")
        with self.assertRaises(refs.RefError):
            refs.parse("fees-7")

    def test_id_patterns(self):
        """[api-F7] The ID patterns of references are fixed."""
        self.assertTrue(refs.AREA_ID.match("rebuild-config"))
        self.assertFalse(refs.AREA_ID.match("Fees"))
        self.assertFalse(refs.AREA_ID.match("a--b"))
        self.assertTrue(refs.DECISION_ID.match("D00001"))
        self.assertTrue(refs.DECISION_ID.match("D123456"))
        self.assertFalse(refs.DECISION_ID.match("D0001"))
        self.assertTrue(refs.EVENT_ID.match("E00002"))
        self.assertTrue(refs.REQ_ID.match("E00002.R1"))
        self.assertFalse(refs.REQ_ID.match("E00002.R"))
        self.assertTrue(refs.QUESTION_ID.match("Q7"))
        self.assertFalse(refs.QUESTION_ID.match("Q?"))
        self.assertTrue(refs.COMPARISON_ID.match("A00001"))
        self.assertTrue(refs.RULE_ID.match("fees-F1"))
        self.assertFalse(refs.RULE_ID.match("fees-01"))
        self.assertEqual(refs.guess_kind("D00003"), "decision")
        self.assertEqual(refs.guess_kind("rebuild-config-3"), "rule")

    def test_reference_object(self):
        """[api-44] A reference object carries ref and, where known, path, line and anchor."""
        self.assertEqual(refs.ref_object("rule:fees-7"), {"ref": "rule:fees-7"})
        self.assertEqual(refs.ref_object("rule:fees-7", ".amber/x.md", 23, "fees-7"),
                         {"ref": "rule:fees-7", "path": ".amber/x.md", "line": 23, "anchor": "fees-7"})


class ValidatorTests(unittest.TestCase):
    def test_shipped_schema_accepts_and_rejects(self):
        """[api-39] Documents validate against the shipped schema; wrong ones are rejected with messages."""
        good = jsonio.document("last-run", {
            "skill": "resolve", "startedAt": "2026-12-21T08:00:00+01:00", "endedAt": "2026-12-21T08:01:00+01:00",
            "result": "ok", "summary": "s", "changed": [], "questionsAsked": [],
            "nextAction": {"who": "user", "what": "none"}})
        self.assertEqual(validator.validate_named(good, "last-run"), [])
        bad = dict(good, result="great", changed="x")
        errors = validator.validate_named(bad, "last-run")
        self.assertTrue(any("result" in e for e in errors))
        self.assertTrue(any("changed" in e for e in errors))
        del bad["skill"]
        self.assertTrue(any("skill" in e for e in validator.validate_named(bad, "last-run")))

    def test_subset_features(self):
        """[api-39] The validator supports anyOf, const, enum, pattern, minimum, additionalProperties and $ref."""
        schema = {"type": "object", "properties": {
            "a": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            "n": {"type": "integer", "minimum": 1, "maximum": 3},
            "p": {"type": "string", "pattern": "^x"},
            "m": {"type": "object", "properties": {}, "additionalProperties": {"$ref": "#/$defs/s"}}},
            "$defs": {"s": {"type": "string"}}}
        self.assertEqual(validator.validate({"a": None, "n": 2, "p": "xy", "m": {"k": "v"}}, schema), [])
        self.assertTrue(validator.validate({"n": 0}, schema))
        self.assertTrue(validator.validate({"n": True}, schema))
        self.assertTrue(validator.validate({"p": "yx"}, schema))
        self.assertTrue(validator.validate({"m": {"k": 1}}, schema))
        self.assertTrue(validator.validate({"a": 3}, schema))


class LogAndLastRunTests(ProjectTestCase):
    def test_log_line(self):
        """[api-6] A change-log line holds time, command, skill, changed references and result."""
        log.append_log(self.root, "decision new", "resolve", ["file:.amber/x.md"], "ok")
        lines = read_text_lf(log.log_path(self.root)).strip().split("\n")
        entry = json.loads(lines[0])
        self.assertEqual(list(entry), ["at", "command", "skill", "changed", "result"])
        self.assertEqual(validator.validate_named(entry, "log-entry"), [])
        self.assertEqual(entry["skill"], "resolve")
        log.append_log(self.root, "index", None, [], "ok")
        self.assertIsNone(json.loads(read_text_lf(log.log_path(self.root)).strip().split("\n")[1])["skill"])

    def test_log_rotation(self):
        """[api-7] The change log is rotated at the size limit and the old part gets a numeric suffix."""
        path = log.log_path(self.root)
        for _ in range(3):
            log.append_log(self.root, "c", None, [], "ok", max_bytes=50)
            log.append_log(self.root, "c", None, [], "ok", max_bytes=50)
        names = sorted(p.name for p in path.parent.iterdir())
        self.assertIn("log.jsonl", names)
        self.assertIn("log.jsonl.1", names)
        self.assertIn("log.jsonl.2", names)
        for part in path.parent.glob("log.jsonl*"):
            for line in read_text_lf(part).strip().split("\n"):
                json.loads(line)

    def test_last_run_written_and_validated(self):
        """[api-16] A skill's result is written to its last-run file and validated against the schema."""
        path = lastrun.write_last_run(self.root, "resolve", "2026-12-21T08:00:00+01:00", None, "ok", "done",
                                      ["rule:fees-1"], ["question:Q1"])
        self.assertEqual(path.name, "resolve.json")
        doc = json.loads(read_text_lf(path))
        self.assertEqual(doc["skill"], "resolve")
        self.assertEqual(doc["changed"], ["rule:fees-1"])
        self.assertEqual(validator.validate_named(doc, "last-run"), [])
        with self.assertRaises(ValueError):
            lastrun.write_last_run(self.root, "resolve", "now", None, "great", "x")


if __name__ == "__main__":
    unittest.main()
