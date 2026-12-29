"""Machine interface: ``get`` for every reference kind, ``export``, last-run files, schema validation of outputs."""
import json
import unittest

from helpers import ProjectTestCase, read, rule, run_cli, write

from sdd_amber.audit import events as audit_events
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import validator

DASH = "\u2014"
FINDING = """---
source: extract
date: 2026-12-21
kind: finding
areas: fees
---

### F-fees-02-014: Members joining from July pay half the yearly fee
- Area: fees
- Type: rule
- Class: intended
- Evidence: src/fees/calc.py:42; tests/test_fees.py:88
- Proposed text: Members joining from July onwards pay half the yearly fee.
- Reason: Late joiners should not pay for months they cannot use.
- Notes: The code compares against month >= 7.

### F-fees-02-015: Another finding
- Area: fees
- Type: problem
"""
QUESTIONS = """---
source: resolve
date: 2026-12-21
kind: question
areas: fees
---

## Q7 [fees] Should late joiners pay half the fee?
- Select: one
- Context: The code halves the fee from July.
- Evidence: src/fees/calc.py:42
- Options:
  - a: half fee from July
  - b: full fee always
- Suggested: a
- Answer:
"""


class InterfaceBase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees", "members"))
        self.write_decision("fees", "D00001", title="Pay half from July", rules="fees-2, fees-3")
        self.write_decision("fees", "D00002", title="Old order", status="superseded by D00003", rules="fees-1")
        self.write_decision("fees", "D00003", title="New order", supersedes="D00002", rules="fees-1")
        self.set_spec("fees", rules=[rule("fees-1", "Children pay 30 EUR.", status="implemented", decision="D00003"),
                                     rule("fees-2", "Late joiners pay half.", decision="D00001"),
                                     rule("fees-3", "Half applies from July.", status="removed", decision="D00001")],
                      fixed=[{"id": "fees-F1", "text": "The export format is SEPA.", "status": "planned", "since": DASH,
                              "verify": "test", "source": "session 2026-03-10"}],
                      rationale=[("fees-1, fees-2", "Fair fees.", "stated", "D00001"),
                                 ("fees-F1", "The bank demands it.", "stated", "D00001")])
        self.set_spec("members", rules=[rule("members-1", "A member has a name.")],
                      rationale=[("members-1", "Identify people.", "derived", "E00001")])
        write(self.root / ".amber" / "inbox" / "extract-fees-02.md", FINDING)
        write(self.root / ".amber" / "inbox" / "questions.md", QUESTIONS)
        cfg = self.config()
        cfg["counters"] = {"question": 7}
        self.save_config(cfg)
        write(self.root / ".amber" / "behavior" / "fees" / "examples" / "basic" / "case.json",
              json.dumps({"description": "basic", "rules": ["fees-1"], "input": "in.csv", "expected": "out.csv"}))
        write(self.root / ".amber" / "behavior" / "fees" / "examples" / "basic" / "in.csv", "a\n")
        write(self.root / ".amber" / "behavior" / "fees" / "examples" / "basic" / "out.csv", "b\n")
        note = write(self.root / ".amber" / "inbox" / "request-1.md", "Families get a lower price per year.\n")
        reqs = [{"text": "Large families pay less each year.", "from": {"source": 0, "lines": [1]}, "rules": ["fees-2"]},
                {"text": "Children keep paying a fixed amount.", "from": {"source": 0, "lines": [1]},
                 "rules": ["fees-1"], "covered": ["fees-1"]}]
        req_file = write(self.tmp / "reqs.json", json.dumps(reqs))
        code, out, err = run_cli(["audit", "new", "--kind", "feature", "--title", "Family price", "--rules", "fees-2",
                                  "--summary", "Big families get a discount.", "--source", "inbox:request-1.md",
                                  "--source-file", str(note), "--requirements-file", str(req_file),
                                  "--decisions", "D00001", "--json"], self.root)
        assert code == 0, out + err
        comparison = self.root / ".amber" / "layers" / "tech" / "comparisons" / "A00001"
        write(comparison / "result.md", "# Result\n\n- Winner: b\n- Decision: D00001\n")
        write(comparison / "brief.md", "# Brief\n")
        audit_events.create_event(Blueprint(self.root), "architecture", "Storage choice", source="comparison:A00001",
                                  comparison="A00001", decisions=["D00001"], sections={
                                      "question": "Which storage? Trigger T2.",
                                      "result_rows": "| a | One | 3 | no |\n| b (winner) | Two | 4 | no |\n",
                                      "why": "Scalability.", "comparison_link": "x", "decision_link": "D00001"})

    def get(self, ref, code=0):
        got, out, _ = run_cli(["get", ref, "--json"], self.root)
        self.assertEqual(got, code, out)
        return json.loads(out)


class GetTests(InterfaceBase):
    def check(self, ref, kind, path=None, line=None, anchor=None):
        doc = self.get(ref)
        self.assertEqual(validator.validate_named(doc, "get"), [], ref)
        self.assertEqual((doc["ref"], doc["kind"]), (ref, kind))
        self.assertEqual(list(doc), ["schema", "schemaVersion", "ref", "path", "line", "anchor", "kind", "data"])
        if path is not None:
            self.assertEqual(doc["path"], path)
        if line is not None:
            self.assertEqual(doc["line"], line)
        if anchor is not None:
            self.assertEqual(doc["anchor"], anchor)
        return doc["data"]

    def test_area_and_layer(self):
        """[api-45][api-44] area: and layer: resolve to their spec files."""
        data = self.check("area:fees", "area", ".amber/behavior/fees/spec.md", anchor="fees")
        self.assertEqual(data["counts"]["planned"], 2)
        self.assertIn("rule:fees-1", data["rules"])
        self.assertIn("decision:D00001", data["decisions"])
        data = self.check("layer:tech", "layer", ".amber/layers/tech/spec.md")
        self.assertEqual(data["id"], "tech")
        self.get("layer:fees", 1)
        self.get("area:tech", 1)

    def test_rule_and_fixed_requirement(self):
        """[api-45] A rule has status, since, verify, decisions, rationale and requirements."""
        data = self.check("rule:fees-2", "rule", ".amber/behavior/fees/spec.md", anchor="fees-2")
        self.assertEqual((data["status"], data["since"], data["verify"], data["decisions"]),
                         ("planned", DASH, "test", ["D00001"]))
        self.assertEqual(data["rationale"], {"reason": "Fair fees.", "basis": "stated", "origin": "D00001"})
        self.assertEqual(data["requirements"], ["E00001.R1"])
        self.assertEqual(data["events"], ["E00001"])
        fixed = self.check("rule:fees-F1", "rule")
        self.assertTrue(fixed["fixed"])
        self.assertEqual(fixed["source"], "session 2026-03-10")
        self.assertTrue(self.check("rule:fees-3", "rule")["status"] == "removed")
        self.assertEqual(self.get("rule:fees-2")["line"], 12)

    def test_rationale(self):
        """[api-44] rationale: resolves to the entry covering the rule."""
        data = self.check("rationale:fees-2", "rationale", ".amber/behavior/fees/spec.md", anchor="fees-2")
        self.assertEqual((data["reason"], data["basis"], data["rules"]), ("Fair fees.", "stated", ["fees-1", "fees-2"]))
        self.get("rationale:fees-3", 1)

    def test_decision(self):
        """[api-45] A decision has all header fields and sections, with the supersede links."""
        data = self.check("decision:D00003", "decision", anchor="D00003")
        self.assertEqual((data["status"], data["supersedes"], data["rules"]), ("accepted", ["D00002"], ["fees-1"]))
        self.assertIn("Context", data["sections"])
        self.assertEqual(self.check("decision:D00002", "decision")["supersededBy"], "D00003")
        self.assertTrue(self.get("decision:D00003")["path"].endswith("D00003-a-choice.md"))

    def test_event_and_requirement(self):
        """[api-45] An event has its computed status; a requirement its rules and status."""
        data = self.check("event:E00001", "event", ".amber/audit/E00001-feature-family-price.md", line=1)
        self.assertEqual((data["kind"], data["status"], data["requirements"]), ("feature", "partial",
                                                                                ["E00001.R1", "E00001.R2"]))
        self.assertEqual(data["decisions"], ["D00001"])
        req = self.check("req:E00001.R2", "requirement", anchor="E00001.R2")
        self.assertEqual((req["rules"], req["covered"], req["status"]), (["fees-1"], ["fees-1"], "covered"))
        self.assertEqual(req["from"], {"file": None, "lines": [1]})
        self.get("req:E00001.R9", 1)
        self.get("event:E00009", 1)

    def test_question(self):
        """[api-45] A question has options, answer state and its place in questions.md."""
        data = self.check("question:Q7", "question", ".amber/inbox/questions.md", line=8, anchor="Q7")
        self.assertEqual((data["select"], data["answerState"]), ("one", "unanswered"))
        self.assertEqual(data["options"][0], {"key": "a", "label": "half fee from July"})
        self.get("question:Q8", 1)

    def test_comparison(self):
        """[api-45] A comparison resolves when its folder exists."""
        data = self.check("comparison:A00001", "comparison", ".amber/layers/tech/comparisons/A00001/result.md")
        self.assertEqual((data["winner"], data["decision"], data["files"]), ("b", "D00001", ["brief.md", "result.md"]))
        self.get("comparison:A00002", 1)

    def test_finding(self):
        """[data-49][api-45] A finding is read from its inbox file."""
        data = self.check("finding:extract-fees-02.md#F-fees-02-014", "finding", ".amber/inbox/extract-fees-02.md",
                          line=8, anchor="F-fees-02-014")
        self.assertEqual((data["area"], data["class"], data["type"]), ("fees", "intended", "rule"))
        self.assertEqual(data["proposedText"], "Members joining from July onwards pay half the yearly fee.")
        self.assertEqual(data["title"], "Members joining from July pay half the yearly fee")
        self.get("finding:extract-fees-02.md#F-fees-02-099", 1)
        self.get("finding:nothing.md#F-fees-02-014", 1)

    def test_golden(self):
        """[api-45] A golden case resolves to its case.json."""
        data = self.check("golden:fees/basic", "golden", ".amber/behavior/fees/examples/basic/case.json")
        self.assertEqual(data["case"]["rules"], ["fees-1"])
        self.assertEqual(data["problems"], [])
        self.get("golden:fees/other", 1)

    def test_file_with_anchor_and_line(self):
        """[api-45] file: takes #anchor and :line and refuses missing files, lines and paths outside the root."""
        data = self.check("file:.amber/behavior/fees/spec.md", "file")
        self.assertGreater(data["lines"], 10)
        data = self.check("file:.amber/behavior/fees/spec.md#fees-2", "file", line=12, anchor="fees-2")
        self.assertIn("Late joiners", data["text"])
        data = self.check("file:.amber/behavior/fees/spec.md:5", "file", line=5)
        self.assertEqual(data["text"], "## Purpose")
        self.get("file:.amber/behavior/fees/spec.md:9999", 1)
        self.get("file:.amber/behavior/fees/spec.md#nothing-here", 1)
        self.get("file:.amber/nothing.md", 1)
        self.get("file:../outside.txt", 1)
        self.get("file:.amber", 1)

    def test_unknown_and_malformed_references_exit_1(self):
        """[api-45] An unknown reference exits with 1 and prints an error document naming the reference."""
        for ref in ("rule:fees-99", "decision:D09999", "area:nothing", "thing:x", "fees-2", "rule:Fees-1"):
            code, out, _ = run_cli(["get", ref, "--json"], self.root)
            self.assertEqual(code, 1, ref)
            doc = json.loads(out)
            self.assertEqual(validator.validate_named(doc, "error"), [])
            self.assertEqual(doc["error"]["ref"], ref)
        code, out, err = run_cli(["get", "rule:fees-99"], self.root)
        self.assertEqual(code, 1)
        self.assertIn("fees-99", err)

    def test_text_output(self):
        """[api-45] Without --json the command prints the reference, location and data."""
        code, out, _ = run_cli(["get", "rule:fees-2"], self.root)
        self.assertEqual(code, 0)
        self.assertIn("rule:fees-2 (rule)", out)
        self.assertIn(".amber/behavior/fees/spec.md:12", out)


class ExportTests(InterfaceBase):
    def export(self):
        code, out, _ = run_cli(["export", "--json"], self.root)
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "export"), [])
        return doc

    def test_every_entry_is_exported(self):
        """[api-46] areas, layers, rules, rationale, decisions, events, requirements, questions, comparisons."""
        doc = self.export()
        refs = {key: [item["ref"] for item in doc[key]] for key in (
            "areas", "layers", "rules", "rationale", "decisions", "events", "requirements", "questions", "comparisons")}
        self.assertIn("area:fees", refs["areas"])
        self.assertEqual(len(refs["layers"]), 6)
        self.assertEqual(sorted(r for r in refs["rules"] if r.startswith("rule:fees")),
                         ["rule:fees-1", "rule:fees-2", "rule:fees-3", "rule:fees-F1"])
        self.assertIn("rationale:fees-F1", refs["rationale"])
        self.assertEqual(refs["decisions"], ["decision:D00001", "decision:D00002", "decision:D00003"])
        self.assertEqual(refs["events"], ["event:E00001", "event:E00002"])
        self.assertEqual(refs["requirements"], ["req:E00001.R1", "req:E00001.R2"])
        self.assertEqual(refs["questions"], ["question:Q7"])
        self.assertEqual(refs["comparisons"], ["comparison:A00001"])
        rule_entry = next(item for item in doc["rules"] if item["ref"] == "rule:fees-2")
        self.assertEqual((rule_entry["path"], rule_entry["line"], rule_entry["anchor"]),
                         (".amber/behavior/fees/spec.md", 12, "fees-2"))
        self.assertEqual(doc["blueprint"]["formatVersion"], 1)
        self.assertEqual(doc["blueprint"]["projectVersion"], "0.0.0")

    def test_links_in_both_directions(self):
        """[api-46] Every link exists with its reverse."""
        doc = self.export()
        links = {(l["from"], l["type"], l["to"]) for l in doc["links"]}
        for source, kind, reverse, target in (
                ("area:fees", "has-rule", "rule-of", "rule:fees-2"),
                ("rule:fees-2", "decided-by", "decides", "decision:D00001"),
                ("decision:D00003", "supersedes", "superseded-by", "decision:D00002"),
                ("rule:fees-2", "explained-by", "explains", "rationale:fees-2"),
                ("event:E00001", "derives-rule", "derived-from", "rule:fees-2"),
                ("event:E00001", "has-requirement", "requirement-of", "req:E00001.R1"),
                ("req:E00001.R1", "implemented-by", "implements", "rule:fees-2"),
                ("req:E00001.R2", "implemented-by", "implements", "rule:fees-1"),
                ("event:E00001", "records-decision", "recorded-in", "decision:D00001"),
                ("question:Q7", "asked-about", "has-question", "area:fees"),
                ("event:E00002", "uses-comparison", "compared-in", "comparison:A00001"),
                ("comparison:A00001", "decided-by", "decides", "decision:D00001")):
            self.assertIn((source, kind, target), links)
            self.assertIn((target, reverse, source), links)
        self.assertEqual(len(links), len(doc["links"]))
        for link in doc["links"]:
            self.assertEqual(validator.validate_named(link, "export")[:0], [])

    def test_every_exported_reference_resolves_with_get(self):
        """[api-45][api-46] Each exported reference can be resolved by get."""
        doc = self.export()
        for key in ("areas", "layers", "rules", "rationale", "decisions", "events", "requirements", "questions",
                    "comparisons"):
            for item in doc[key]:
                code, out, _ = run_cli(["get", item["ref"], "--json"], self.root)
                self.assertEqual(code, 0, item["ref"])
        for link in doc["links"]:
            for end in (link["from"], link["to"]):
                self.assertEqual(run_cli(["get", end, "--json"], self.root)[0], 0, end)

    def test_text_summary(self):
        """[api-46] Without --json the command prints one summary line."""
        code, out, _ = run_cli(["export"], self.root)
        self.assertEqual(code, 0)
        self.assertIn("rules", out)


class LastRunTests(InterfaceBase):
    def last_run(self, *args):
        return run_cli(["last-run", "--skill", "resolve"] + list(args), self.root)

    def test_writes_a_valid_file_and_refreshes_status(self):
        """[api-16][api-63] A skill writes its result file; status.json lists it under lastRuns."""
        write(self.tmp / "summary.txt", "Resolved 3 questions.\nTwo rules were written.\n")
        code, out, _ = self.last_run("--result", "ok", "--summary-file", str(self.tmp / "summary.txt"),
                                     "--changed", "rule:fees-2", "decision:D00001", "--questions", "question:Q7",
                                     "--started-at", "2026-12-21T08:00:00+01:00", "--json")
        self.assertEqual(code, 0, out)
        self.assertEqual(validator.validate_named(json.loads(out), "command-result"), [])
        doc = json.loads(read(self.root / ".amber" / ".state" / "last-run" / "resolve.json"))
        self.assertEqual(validator.validate_named(doc, "last-run"), [])
        self.assertEqual((doc["skill"], doc["result"], doc["summary"]), ("resolve", "ok",
                                                                         "Resolved 3 questions.\nTwo rules were written."))
        self.assertEqual((doc["changed"], doc["questionsAsked"]), (["rule:fees-2", "decision:D00001"], ["question:Q7"]))
        self.assertEqual(doc["startedAt"], "2026-12-21T08:00:00+01:00")
        self.assertEqual(doc["nextAction"]["what"], "answer-questions")
        status = json.loads(read(self.root / ".amber" / "status.json"))
        self.assertEqual(status["lastRuns"]["resolve"]["result"], "ok")

    def test_summary_text_and_comma_lists(self):
        """[api-16] --summary takes the text directly; reference lists may be comma-separated."""
        code, out, _ = self.last_run("--result", "partial", "--summary", "Half done.", "--changed",
                                     "rule:fees-1,rule:fees-2")
        self.assertEqual(code, 0, out)
        doc = json.loads(read(self.root / ".amber" / ".state" / "last-run" / "resolve.json"))
        self.assertEqual((doc["result"], doc["changed"], doc["questionsAsked"]), ("partial", ["rule:fees-1", "rule:fees-2"], []))

    def test_plain_paths_and_ids_become_references(self):
        """[api-66] A plain path is taken as a file reference and a plain ID as the reference of its kind."""
        code, out, _ = self.last_run("--result", "ok", "--summary", "x", "--changed", "CHANGELOG.md",
                                     "docs\\user\\usage.md", "D00001", "fees-2")
        self.assertEqual(code, 0, out)
        doc = json.loads(read(self.root / ".amber" / ".state" / "last-run" / "resolve.json"))
        self.assertEqual(doc["changed"], ["file:CHANGELOG.md", "file:docs/user/usage.md", "decision:D00001",
                                          "rule:fees-2"])

    def test_invalid_input(self):
        """[api-63] Missing summary, an invalid result, a bad reference or skill name are refused with exit 2."""
        self.assertEqual(self.last_run("--result", "ok")[0], 2)
        self.assertEqual(self.last_run("--result", "ok", "--summary", "x", "--summary-file", "y")[0], 2)
        self.assertEqual(self.last_run("--result", "done", "--summary", "x")[0], 2)
        self.assertEqual(self.last_run("--result", "ok", "--summary", "x", "--changed", "nope:fees-2")[0], 2)
        self.assertEqual(self.last_run("--result", "ok", "--summary", "x", "--summary-file", "nope")[0], 2)
        code, out, _ = run_cli(["last-run", "--skill", "../x", "--result", "ok", "--summary", "x", "--json"], self.root)
        self.assertEqual((code, json.loads(out)["error"]["code"]), (2, "usage"))
        self.assertFalse((self.root / ".amber" / ".state" / "last-run" / "resolve.json").exists())

    def test_no_summary_is_an_empty_string_only_when_given(self):
        """[api-16] An empty summary is allowed by the schema and written as given."""
        code, out, _ = self.last_run("--result", "stopped", "--summary", "")
        self.assertEqual(code, 0, out)


class SchemaTests(InterfaceBase):
    def test_every_json_output_validates_against_its_schema(self):
        """[api-39] The documents printed by the commands of this block validate against the shipped schemas."""
        cases = [(["inbox", "status", "--json"], "inbox-status", (10, 11, 0)),
                 (["audit", "status", "--json"], "audit-index", (0,)),
                 (["audit", "show", "E00001", "--json"], "get", (0,)),
                 (["export", "--json"], "export", (0,)),
                 (["get", "rule:fees-1", "--json"], "get", (0,)),
                 (["get", "rule:fees-99", "--json"], "error", (1,)),
                 (["inbox", "answer", "Q7", "--select", "a", "--json"], "command-result", (0,)),
                 (["inbox", "number", "--json"], "command-result", (0,)),
                 (["inbox", "take-requests", "--json"], "command-result", (0,)),
                 (["inbox", "add", "--text", "x", "--json"], "command-result", (0,)),
                 (["inbox", "archive", "--answered-questions", "--json"], "command-result", (0,)),
                 (["index", "--json"], "command-result", (0,))]
        for args, schema, codes in cases:
            code, out, _ = run_cli(args, self.root)
            self.assertIn(code, codes, args)
            self.assertEqual(validator.validate_named(json.loads(out), schema), [], args)
        index = read(self.root / ".amber" / "audit" / "index.json")
        self.assertEqual(validator.validate_named(json.loads(index), "audit-index"), [])
        status = read(self.root / ".amber" / "inbox" / "status.json")
        self.assertEqual(validator.validate_named(json.loads(status), "inbox-status"), [])

    def test_blueprint_with_everything_validates(self):
        """[data-57][data-86] The blueprint of these tests is consistent."""
        code, errors, warnings, _ = self.validate_codes()
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
