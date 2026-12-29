"""Audit trail: ``audit new`` checks and event format, computed status, ``audit/index.json``, validation."""
import json
import unittest

from helpers import ProjectTestCase, read, rule, run_cli, write

from sdd_amber.audit import events as audit_events, wording
from sdd_amber.blueprint import audit as audit_parse
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import validator

DASH = "\u2014"
NOTE = ("---\nsource: human\ndate: 2026-12-21\nkind: note\nareas: \n---\n\n"
        "Families with three or more members should get twenty percent off the whole yearly fee.\n"
        "Children count as family members. The club lost several families because it was too expensive.\n"
        "Please apply it on the yearly invoice.\n")
EVENT_FILE = "E00001-feature-family-discount.md"


class AuditBase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees", "members"))
        self.set_spec("fees", rules=[rule("fees-1", "A child pays 30 EUR per year.", status="implemented"),
                                     rule("fees-2", "Families with 3+ members get 20% off the total."),
                                     rule("fees-3", "The family discount is applied after the half-year reduction."),
                                     rule("fees-4", "The yearly invoice is created on 1 January.", status="implemented")],
                      rationale=[("fees-1, fees-2, fees-3, fees-4", "Keep large families.", "stated", "E00001")])
        self.set_spec("members", rules=[rule("members-1", "A family is a group with the same billing address.")],
                      rationale=[("members-1", "Needed for the discount.", "derived", "E00001")])
        self.note = write(self.root / ".amber" / "inbox" / "request-2026-12-21-1.md", NOTE)
        self.audit_dir = self.root / ".amber" / "audit"

    def req_file(self, items, name="requirements.json"):
        return str(write(self.tmp / name, json.dumps(items)))

    def good_requirements(self):
        return [
            {"text": "A family of at least three members receives a 20% reduction of its total yearly fee.",
             "reason": None, "from": {"source": 0, "lines": [8, 9]}, "type": "rule", "rules": ["fees-2"],
             "note": "merged duplicate"},
            {"text": "Children are counted as family members for this reduction.",
             "reason": "Families with children are the group that left.", "from": {"source": 0, "lines": [9]},
             "type": "rule", "rules": ["members-1"]},
            {"text": "The reduction appears on the yearly invoice.", "reason": None,
             "from": {"source": 0, "lines": [10]}, "rules": ["fees-4", "fees-3"], "covered": ["fees-4"]}]

    def new(self, *extra):
        args = ["audit", "new", "--kind", "feature", "--title", "Family discount",
                "--rules", "fees-2, fees-3, members-1", "--summary",
                "A discount for large families on the yearly fee, where children count towards the family size.",
                "--reason", "The club wants to keep large families as members.", "--reason-basis", "stated",
                "--requirements-file", self.req_file(self.good_requirements())]
        if "--source" not in extra:
            args += ["--source", "inbox:archive/2026-12-21/request-2026-12-21-1.md", "--source-file", str(self.note)]
        return run_cli(args + list(extra) + ["--json"], self.root)

    def create(self):
        code, out, err = self.new()
        self.assertEqual(code, 0, out + err)
        return json.loads(out)

    def event_names(self):
        return sorted(p.name for p in self.audit_dir.glob("E*.md")) if self.audit_dir.is_dir() else []

    def refuses(self, expected_code, *extra, reqs=None):
        before = self.event_names()
        args = list(extra)
        if reqs is not None:
            args += ["--requirements-file", self.req_file(reqs, "other.json")]
        code, out, _ = self.new(*args)
        self.assertEqual(code, 1, out)
        doc = json.loads(out)
        self.assertEqual(doc["error"]["code"], expected_code, doc)
        self.assertEqual(before, self.event_names())
        return doc


class CreateEventTests(AuditBase):
    def test_event_file_format(self):
        """[data-77][data-78][data-79][data-80][data-84] A feature event has the exact format of section 3.14."""
        doc = self.create()
        self.assertEqual(doc["event"]["ref"], "event:E00001")
        self.assertEqual(doc["requirements"], ["E00001.R1", "E00001.R2", "E00001.R3"])
        path = self.audit_dir / EVENT_FILE
        today = read(path).split("- Date: ")[1].split("\n")[0]
        self.assertEqual(read(path), (
            "# E00001 \u2013 Family discount\n\n- Kind: feature\n- Date: <TODAY>\n"
            "- Source: inbox:archive/2026-12-21/request-2026-12-21-1.md\n- Areas: fees, members\n"
            "- Rules: fees-2, fees-3, members-1\n- Decisions: \u2014\n- Comparison: \u2014\n- Relates to: \u2014\n\n"
            "## Summary\nA discount for large families on the yearly fee, where children count towards the family size.\n\n"
            "## Business reason\nThe club wants to keep large families as members. (stated)\n\n"
            "## Requirements\n| ID | Requirement | Reason | From source | Rules |\n|---|---|---|---|---|\n"
            "| E00001.R1 | A family of at least three members receives a 20% reduction of its total yearly fee. | "
            "see business reason | lines 8\u20139 (merged duplicate) | fees-2 |\n"
            "| E00001.R2 | Children are counted as family members for this reduction. | "
            "Families with children are the group that left. | line 9 | members-1 |\n"
            "| E00001.R3 | The reduction appears on the yearly invoice. | see business reason | line 10 | "
            "fees-4 (already covered), fees-3 |\n\n"
            "## Readiness\nNot recorded.\n\n"
            "## Derived rules\n| Rule | Text when recorded |\n|---|---|\n"
            "| fees-2 | Families with 3+ members get 20% off the total. |\n"
            "| fees-3 | The family discount is applied after the half-year reduction. |\n"
            "| members-1 | A family is a group with the same billing address. |\n\n"
            "## Assumptions\nNone.\n").replace("<TODAY>", today))
        event = audit_parse.parse_event(path)
        self.assertEqual(event.problems, [])
        self.assertEqual(event.reqs[2].covered, ["fees-4"])
        self.assertEqual(event.reqs[0].lines, [8, 9])

    def test_ids_are_allocated_by_the_cli(self):
        """[data-77] IDs are the highest existing ID + 1, also when numbers were skipped."""
        self.create()
        write(self.audit_dir / "E00007-baseline-old.md", "x\n")
        code, out, _ = run_cli(["audit", "new", "--kind", "baseline", "--title", "From extract", "--rules", "fees-1",
                                "--source", "extract", "--json"], self.root)
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["event"]["ref"], "event:E00008")

    def test_print_lines_numbers_the_source(self):
        """[data-82] --print-lines prints the numbered source (physical lines) and writes nothing."""
        code, out, _ = run_cli(["audit", "new", "--source", "inbox:" + self.note.name, "--print-lines"], self.root)
        self.assertEqual(code, 0)
        lines = out.split("\n")
        self.assertEqual(lines[0], "1: ---")
        self.assertTrue(lines[7].startswith("8: Families with three"))
        self.assertEqual(self.event_names(), [])
        self.assertEqual(len([line for line in lines if line]), 10)

    def test_source_text_is_never_copied(self):
        """[data-82][data-F5] The event contains no sentence of the source note."""
        self.create()
        text = read(self.audit_dir / EVENT_FILE)
        for line in NOTE.split("\n")[6:]:
            if line:
                self.assertNotIn(line, text)

    def test_prompt_source_uses_and_deletes_the_draft(self):
        """[data-82] A prompt source is checked against the draft file, which is deleted afterwards."""
        draft = self.root / ".amber" / ".state" / "audit-draft-source.md"
        write(draft, "Give big families a discount on the fee.\n")
        reqs = [{"text": "Large families pay a reduced yearly fee.", "from": {"source": 0, "lines": [1]},
                 "rules": ["fees-2"]}]
        args = ["audit", "new", "--kind", "feature", "--title", "Big families", "--rules", "fees-2", "--summary",
                "Families of several members pay less per year.", "--requirements-file", self.req_file(reqs), "--json"]
        code, out, _ = run_cli(["audit", "new", "--source", "prompt", "--print-lines"], self.root)
        self.assertEqual(out.strip(), "1: Give big families a discount on the fee.")
        code, out, _ = run_cli(args, self.root)
        self.assertEqual(code, 0, out)
        self.assertFalse(draft.exists())
        text = read(self.audit_dir / "E00001-feature-big-families.md")
        self.assertIn("- Source: prompt\n", text)
        self.assertIn("| prompt | fees-2 |", text)
        self.assertIn("## Readiness\nPath A, checked by Claude.", text)
        code, out, _ = run_cli(args, self.root)   # the draft is gone
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["error"]["code"], "audit-source-missing")

    def test_index_carries_requirements_with_reasons_and_sources(self):
        """[data-85] The index carries requirements with reasons, sources and covered rules."""
        self.create()
        feature = json.loads(read(self.audit_dir / "index.json"))["features"][0]
        self.assertEqual(feature["sources"], [{"path": ".amber/inbox/archive/2026-12-21/request-2026-12-21-1.md"}])
        r1, r2, r3 = feature["requirements"]
        self.assertIsNone(r1["reason"])
        self.assertEqual(r2["reason"], "Families with children are the group that left.")
        self.assertEqual(r1["from"], {"source": 0, "lines": [8, 9]})
        self.assertEqual(r3["covered"], ["fees-4"])
        self.assertEqual(feature["businessReason"], {"text": "The club wants to keep large families as members.",
                                                     "basis": "stated"})


class RefusalTests(AuditBase):
    def test_unknown_ids(self):
        """[data-83] Unknown rule, decision, event and area IDs are refused."""
        self.refuses("unknown-rule", "--rules", "fees-2, fees-3, members-1, fees-99")
        self.refuses("unknown-decision", "--decisions", "D00099")
        self.refuses("unknown-event", "--relates", "E00009")
        self.refuses("unknown-area", "--areas", "nothing")

    def test_line_numbers_must_exist(self):
        """[data-83] A line number the source does not have is refused."""
        reqs = self.good_requirements()
        reqs[0]["from"] = {"source": 0, "lines": [8, 12]}
        self.refuses("audit-line", reqs=reqs)
        reqs[0]["from"] = {"source": 0, "lines": [0]}
        self.refuses("audit-line", reqs=reqs)
        reqs[0]["from"] = {"source": 3, "lines": [1]}
        self.refuses("audit-line", reqs=reqs)

    def test_every_requirement_maps_to_a_rule(self):
        """[data-83] A requirement without rules is refused unless it is out of scope."""
        reqs = self.good_requirements()
        reqs[1]["rules"] = []
        self.refuses("audit-requirement-no-rules", reqs=reqs)
        reqs[1]["type"] = "out-of-scope"
        self.refuses("audit-rule-unmapped", reqs=reqs)          # members-1 is now implied by no requirement
        code, out, _ = self.new("--requirements-file", self.req_file(reqs, "ok.json"), "--rules", "fees-2, fees-3")
        self.assertEqual(code, 0, out)
        self.assertIn("| %s (out of scope) |" % DASH, read(self.audit_dir / EVENT_FILE))
        index = json.loads(read(self.audit_dir / "index.json"))
        self.assertEqual(index["features"][0]["requirements"][1]["status"], "done")

    def test_every_new_rule_has_a_requirement(self):
        """[data-83] A new rule that no requirement maps to is refused, and so is a mapped rule that is not listed."""
        self.refuses("audit-rule-unmapped", "--rules", "fees-2, fees-3, members-1, fees-1")
        self.refuses("audit-rule-not-listed", "--rules", "fees-2, members-1")

    def test_covered_rules(self):
        """[data-83] A covered rule must be one of the requirement's rules and cannot be a new rule."""
        reqs = self.good_requirements()
        reqs[2]["covered"] = ["fees-1"]
        self.refuses("audit-covered", reqs=reqs)
        reqs[2]["covered"] = ["fees-3"]
        self.refuses("audit-covered", reqs=reqs)

    def test_feature_change_needs_relates(self):
        """[data-83][resolve-38] A feature-change without --relates is refused; with it the event names the earlier one."""
        self.create()
        self.refuses("event-relates", "--kind", "feature-change")
        code, out, _ = self.new("--kind", "feature-change", "--relates", "E00001", "--title", "Change it",
                                "--rules", "fees-2, fees-3, members-1")
        self.assertEqual(code, 0, out)
        text = read(self.audit_dir / "E00002-feature-change-change-it.md")
        self.assertIn("- Kind: feature-change", text)
        self.assertIn("- Relates to: E00001\n", text)
        self.assertEqual(audit_parse.parse_event(self.audit_dir / "E00002-feature-change-change-it.md").problems, [])

    def test_summary_and_requirements_needed(self):
        """[resolve-37] A feature event needs a summary and requirements."""
        code, out, _ = self.new("--summary", "")
        self.assertEqual(code, 2)
        code, out, _ = self.new("--requirements-file", self.req_file([], "none.json"))
        self.assertEqual(json.loads(out)["error"]["code"], "audit-requirements")

    def test_invalid_requirement_file(self):
        """[data-80] A broken requirements file is refused with a clear code."""
        write(self.tmp / "broken.json", "{not json")
        code, out, _ = self.new("--requirements-file", str(self.tmp / "broken.json"))
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["error"]["code"], "audit-requirements")
        self.refuses("audit-requirements", reqs=[{"text": "x", "rules": "fees-2"}])
        self.refuses("audit-requirements", reqs=[{"text": "x", "type": "other", "rules": ["fees-2"]}])
        self.refuses("audit-requirements", reqs=[{"text": "x\ny", "rules": ["fees-2"]}])

    def test_source_checks(self):
        """[data-82] Missing or mismatching source files are refused."""
        self.refuses("audit-source", "--source-file", str(self.tmp / "nope.md"))
        self.refuses("audit-source", "--source-file", "%s,%s" % (self.note, self.note))
        code, out, _ = run_cli(["audit", "new", "--kind", "feature", "--title", "x", "--source",
                                "inbox:archive/2026/a.md", "--json"], self.root)
        self.assertEqual(json.loads(out)["error"]["code"], "audit-source")

    def test_layer_and_fixed_types(self):
        """[data-83] type fixed needs a fixed requirement, type layer:<id> a rule of that layer."""
        reqs = self.good_requirements()
        reqs[0]["type"] = "fixed"
        self.refuses("audit-requirement-type", reqs=reqs)
        reqs[0]["type"] = "layer:tech"
        self.refuses("audit-requirement-type", reqs=reqs)
        reqs[0]["type"] = "layer:nothing"
        self.refuses("unknown-area", reqs=reqs)


class WordingTests(AuditBase):
    def test_equal_line_is_refused(self):
        """[data-81] A requirement equal to a source line after normalisation is refused."""
        reqs = self.good_requirements()
        reqs[2]["text"] = "  Please apply it on the YEARLY invoice! "
        doc = self.refuses("audit-user-wording", reqs=reqs)
        self.assertIn("equals line 10", doc["error"]["message"])

    def test_eight_word_run_is_refused(self):
        """[data-81] Eight consecutive words of the source in a requirement, the summary or the reason are refused."""
        reqs = self.good_requirements()
        reqs[0]["text"] = "Each household with three or more members should get twenty percent off the whole yearly fee."
        doc = self.refuses("audit-user-wording", reqs=reqs)
        self.assertIn("run of 8", doc["error"]["message"])
        self.refuses("audit-user-wording", "--summary",
                     "The club lost several families because it was too expensive, so nobody can wait.")
        self.refuses("audit-user-wording", "--reason", "The club lost several families because it was too expensive.")

    def test_seven_words_are_allowed(self):
        """[data-81] A run of seven words is fine."""
        reqs = self.good_requirements()
        reqs[0]["text"] = "Three or more members should get twenty euro less, counted on the total."
        code, out, _ = self.new("--requirements-file", self.req_file(reqs, "ok.json"))
        self.assertEqual(code, 0, out)

    def test_backtick_literals_are_ignored(self):
        """[data-81] Literal values in backticks do not count towards a run."""
        reqs = self.good_requirements()
        reqs[0]["text"] = "Pays `three or more members should get twenty percent off the whole` yearly fee less."
        code, out, _ = self.new("--requirements-file", self.req_file(reqs, "ok.json"))
        self.assertEqual(code, 0, out)

    def test_wording_helpers(self):
        """[data-81] reuse() finds equal lines and runs across wrapped lines."""
        source = wording.Source("note", ["Alpha beta gamma", "delta epsilon zeta eta theta iota kappa"])
        self.assertIn("equals line 1", wording.reuse("alpha, beta, gamma.", [source]))
        self.assertIn("run of 8", wording.reuse("x gamma delta epsilon zeta eta theta iota kappa y", [source]) or "")
        self.assertIsNone(wording.reuse("gamma delta epsilon zeta eta theta iota", [source]))
        self.assertIsNone(wording.reuse("", [source]))
        self.assertEqual(source.numbered(), "1: Alpha beta gamma\n2: delta epsilon zeta eta theta iota kappa\n")

    def test_several_sources(self):
        """[data-82] With several notes, line numbers are checked per note and rows name the note."""
        second = write(self.root / ".amber" / "inbox" / "second.md", "Large clubs need more seats.\nAnd more lockers.\n")
        reqs = self.good_requirements()
        reqs.append({"text": "Seating grows with club size.", "from": {"source": 1, "lines": [1, 2]},
                     "rules": ["fees-1"], "covered": ["fees-1"]})
        args = ["--source", "inbox:request-2026-12-21-1.md, inbox:second.md",
                "--source-file", "%s,%s" % (self.note, second)]
        code, out, _ = self.new(*(args + ["--requirements-file", self.req_file(reqs, "multi.json")]))
        self.assertEqual(code, 0, out)
        text = read(self.audit_dir / EVENT_FILE)
        self.assertIn("| request-2026-12-21-1.md lines 8\u20139 (merged duplicate) |", text)
        self.assertIn("| second.md lines 1\u20132 |", text)
        index = json.loads(read(self.audit_dir / "index.json"))
        self.assertEqual([s["path"] for s in index["features"][0]["sources"]],
                         [".amber/inbox/request-2026-12-21-1.md", ".amber/inbox/second.md"])
        self.assertEqual(index["features"][0]["requirements"][3]["from"], {"source": 1, "lines": [1, 2]})
        reqs[3]["from"] = {"source": 1, "lines": [3]}
        self.refuses("audit-line", *(args + ["--requirements-file", self.req_file(reqs, "bad.json")]))


class OtherKindsTests(AuditBase):
    def test_baseline(self):
        """[resolve-20][data-79] A baseline lists the confirmed rules with their frozen text."""
        code, out, _ = run_cli(["audit", "new", "--kind", "baseline", "--title", "From extract", "--source", "extract",
                                "--rules", "fees-1, fees-4", "--summary", "Rules confirmed from the existing code.",
                                "--json"], self.root)
        self.assertEqual(code, 0, out)
        path = self.audit_dir / "E00001-baseline-from-extract.md"
        self.assertIn("- Kind: baseline\n", read(path))
        self.assertIn("| fees-1 | A child pays 30 EUR per year. |", read(path))
        self.assertEqual(audit_parse.parse_event(path).problems, [])
        index = json.loads(read(self.audit_dir / "index.json"))
        self.assertEqual(index["baselines"], [{"event": "E00001", "rules": 2,
                                               "path": ".amber/audit/E00001-baseline-from-extract.md"}])

    def test_architecture_prescribed(self):
        """[data-79] An architecture event for a prescribed technology has Question, Result and Why."""
        self.write_decision("fees", "D00001", title="Use SQLite")
        self.reindex()
        code, out, _ = run_cli(["audit", "new", "--kind", "architecture", "--title", "Storage", "--source", "prompt",
                                "--summary", "Which storage? Prescribed by the user.", "--decisions", "D00001",
                                "--json"], self.root)
        self.assertEqual(code, 0, out)
        event = audit_parse.parse_event(self.audit_dir / "E00001-architecture-storage.md")
        self.assertEqual(event.problems, [])
        self.assertEqual(event.sections, ["Question", "Result", "Why"])
        entry = json.loads(read(self.audit_dir / "index.json"))["architecture"][0]
        self.assertEqual((entry["trigger"], entry["variants"], entry["decision"]), ("prescribed", [], "D00001"))

    def test_create_event_function_for_architecture_and_rebuild(self):
        """[data-77] create_event() writes architecture events with variants and rebuild events (for arch record and rebuild)."""
        bp = Blueprint(self.root)
        result = audit_events.create_event(bp, "rebuild", "Rebuild to 1.0.0", source="rebuild",
                                           summary="Rebuilt from version 1.0.0.", sections={
                                               "layer_lines": "- tech: python", "model_lines": "- implement: sonnet",
                                               "verification_result": "pass", "report_path": ".amber/rebuild-report.md"})
        self.assertEqual(result.id, "E00001")
        event = audit_parse.parse_event(result.path)
        self.assertEqual((event.problems, event.kind), ([], "rebuild"))
        self.assertEqual(event.sections, ["Summary", "Layer choices", "Models", "Verification"])
        self.write_decision("fees", "D00001")
        write(self.root / ".amber" / "layers" / "tech" / "comparisons" / "A00001" / "result.md",
              "# Result\n\n- Winner: b\n- Decision: D00001\n")
        audit_events.create_event(Blueprint(self.root), "architecture", "Storage choice", source="comparison:A00001",
                                  comparison="A00001", decisions=["D00001"], sections={
                                      "question": "Which storage? Trigger T2.",
                                      "result_rows": "| a | SQLite per club | 3.4 | no |\n| b (winner) | One PostgreSQL database | 4.1 | no |\n| c | Document store | \u2014 | yes |\n",
                                      "why": "Scalability decided.\n\nPasses agreed: yes",
                                      "comparison_link": "comparisons/A00001/result.md", "decision_link": "D00001"})
        index = json.loads(read(self.audit_dir / "index.json"))
        entry = index["architecture"][0]
        self.assertEqual((entry["trigger"], entry["winner"], entry["comparison"], entry["passesAgreed"]),
                         ("T2", "b", "A00001", True))
        self.assertEqual([v["score"] for v in entry["variants"]], [3.4, 4.1, None])
        self.assertEqual([v["excluded"] for v in entry["variants"]], [False, False, True])
        self.assertEqual(index["rebuilds"][0]["event"], "E00001")
        self.assertEqual(validator.validate_named(index, "audit-index"), [])
        self.assertEqual(self.validate_codes()[1], [])


class StatusTests(AuditBase):
    def features(self):
        code, out, _ = run_cli(["audit", "status", "--json"], self.root)
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "audit-index"), [])
        return {f["event"]: f for f in doc["features"]}, doc

    def fees(self, **statuses):
        """Set the fees and members specs; ``statuses`` maps rule IDs to a status (default planned/implemented)."""
        defaults = {"fees-1": "implemented", "fees-2": "planned", "fees-3": "planned", "fees-4": "implemented",
                    "members-1": "planned"}
        defaults.update({key.replace("_", "-"): value for key, value in statuses.items()})
        self.set_spec("fees", rules=[rule(r, "Rule %s." % r, status=defaults[r]) for r in
                                     ("fees-1", "fees-2", "fees-3", "fees-4")],
                      rationale=[("fees-1, fees-2, fees-3, fees-4", "x", "stated", "E00001")])
        self.set_spec("members", rules=[rule("members-1", "Rule members-1.", status=defaults["members-1"])],
                      rationale=[("members-1", "x", "derived", "E00001")])

    def test_computed_status_from_current_rules(self):
        """[status-26][status-22][status-23][data-85] done, partial and planned follow the rule statuses in the specs."""
        self.create()
        self.assertEqual(self.features()[0]["E00001"]["status"], "partial")   # fees-4 was built before
        self.fees(fees_2="implemented")
        features, _ = self.features()
        self.assertEqual(features["E00001"]["status"], "partial")
        self.assertEqual([r["status"] for r in features["E00001"]["requirements"]], ["done", "planned", "partial"])
        self.fees(fees_2="implemented", fees_3="implemented", members_1="implemented")
        features, doc = self.features()
        self.assertEqual(features["E00001"]["status"], "done")
        self.assertEqual((doc["summary"]["done"], features["E00001"]["counts"]["implemented"]), (1, 4))
        self.assertIsNone(features["E00001"]["releasedIn"])

    def test_shortcut_and_released_version(self):
        """[status-24] A shortcut gives done-with-shortcuts; releasedIn is the highest Since once all rules are released."""
        self.create()
        self.write_decision("fees", "D00001", status="shortcut")
        self.set_spec("fees", rules=[rule("fees-1", status="implemented", since="1.0.0"),
                                     rule("fees-2", status="implemented", since="1.2.0"),
                                     rule("fees-3", status="shortcut", since="1.10.0", decision="D00001"),
                                     rule("fees-4", status="implemented", since="1.0.0")],
                      rationale=[("fees-1, fees-2, fees-3, fees-4", "x", "stated", "E00001")])
        self.set_spec("members", rules=[rule("members-1", status="implemented", since="1.2.0")],
                      rationale=[("members-1", "x", "derived", "E00001")])
        features, doc = self.features()
        self.assertEqual(features["E00001"]["status"], "done-with-shortcuts")
        self.assertEqual(features["E00001"]["releasedIn"], "1.10.0")
        self.assertEqual(doc["summary"]["done"], 1)

    def test_replaced_rules_count_through_the_replacement(self):
        """[status-25][status-22] A removed rule counts through the rules of the decision that removed it."""
        self.create()
        self.write_decision("fees", "D00001", rules="fees-3, fees-5")

        def specs(fees5):
            self.set_spec("fees", rules=[rule("fees-1", status="implemented"), rule("fees-2", status="implemented"),
                                         rule("fees-3", status="removed", decision="D00001"),
                                         rule("fees-4", status="implemented"),
                                         rule("fees-5", "New order.", status=fees5, decision="D00001")],
                          rationale=[("fees-1, fees-2, fees-3, fees-4, fees-5", "x", "stated", "E00001")])
            self.set_spec("members", rules=[rule("members-1", status="implemented")],
                          rationale=[("members-1", "x", "derived", "E00001")])
        specs("planned")
        self.assertEqual(self.features()[0]["E00001"]["status"], "partial")   # the replacement is still planned
        specs("implemented")
        self.assertEqual(self.features()[0]["E00001"]["status"], "done")

    def test_drop_and_feature_change_chains(self):
        """[status-26][status-22][status-23] A feature whose rules are all removed is dropped; changes extend the rule set, also through a chain."""
        self.create()
        self.set_spec("fees", rules=[rule("fees-%d" % n, status="implemented" if n < 5 else "planned") for n in range(1, 7)],
                      rationale=[("fees-1, fees-2, fees-3, fees-4, fees-5, fees-6", "x", "stated", "E00001")])
        self.set_spec("members", rules=[rule("members-1", status="implemented")],
                      rationale=[("members-1", "x", "derived", "E00001")])
        self.assertEqual(self.features()[0]["E00001"]["status"], "done")
        reqs = [{"text": "Extra behavior one is added.", "from": {"source": 0, "lines": [8]}, "rules": ["fees-5"]}]
        code, out, _ = run_cli(["audit", "new", "--kind", "feature-change", "--relates", "E00001", "--title", "More",
                                "--rules", "fees-5", "--summary", "One more rule is added to the discount.",
                                "--source-file", str(self.note), "--requirements-file", self.req_file(reqs, "c1.json"),
                                "--json"], self.root)
        self.assertEqual(code, 0, out)
        features, _ = self.features()
        self.assertEqual(features["E00001"]["status"], "partial")
        self.assertEqual(features["E00001"]["changes"], ["E00002"])
        self.assertEqual(features["E00001"]["rules"][-1]["requirements"], ["E00002.R1"])
        reqs = [{"text": "Extra behavior two is added.", "from": {"source": 0, "lines": [9]}, "rules": ["fees-6"]}]
        code, out, _ = run_cli(["audit", "new", "--kind", "feature-change", "--relates", "E00002", "--title", "Even more",
                                "--rules", "fees-6", "--summary", "Another rule joins the discount.",
                                "--source-file", str(self.note), "--requirements-file", self.req_file(reqs, "c2.json"),
                                "--json"], self.root)
        self.assertEqual(code, 0, out)
        features, _ = self.features()
        self.assertEqual(features["E00001"]["changes"], ["E00002", "E00003"])
        self.assertIn("fees-6", [r["id"] for r in features["E00001"]["rules"]])
        self.set_spec("fees", rules=[rule("fees-%d" % n, status="removed") for n in range(1, 7)],
                      rationale=[("fees-1", "x", "stated", "E00001")])
        self.set_spec("members", rules=[rule("members-1", status="removed")])
        features, doc = self.features()
        self.assertEqual(features["E00001"]["status"], "dropped")
        self.assertEqual(doc["summary"]["dropped"], 1)

    def test_covered_requirement_status(self):
        """[status-26][status-27][status-22] A requirement whose rules all existed before and are built is covered."""
        reqs = [{"text": "Children pay a yearly amount that is fixed.", "from": {"source": 0, "lines": [8]},
                 "rules": ["fees-1"], "covered": ["fees-1"]},
                {"text": "Families pay less in total each year.", "from": {"source": 0, "lines": [9]},
                 "rules": ["fees-2"]}]
        code, out, _ = run_cli(["audit", "new", "--kind", "feature", "--title", "Covered", "--rules", "fees-2",
                                "--summary", "Large families pay less.", "--source-file", str(self.note),
                                "--requirements-file", self.req_file(reqs, "cov.json"), "--json"], self.root)
        self.assertEqual(code, 0, out)
        features, _ = self.features()
        feature = next(iter(features.values()))
        self.assertEqual([r["status"] for r in feature["requirements"]], ["covered", "planned"])
        self.assertEqual({r["id"] for r in feature["rules"]}, {"fees-1", "fees-2"})

    def test_status_and_show_commands(self):
        """[status-21][status-22][data-85] audit status filters (--open, --feature); audit show prints the event and its status."""
        self.create()
        code, out, _ = run_cli(["audit", "status"], self.root)
        self.assertIn("E00001 Family discount [partial] 0/3 requirements done", out)
        code, out, _ = run_cli(["audit", "status", "--open", "--json"], self.root)
        self.assertEqual(len(json.loads(out)["features"]), 1)
        code, out, _ = run_cli(["audit", "status", "--feature", "E00001", "--json"], self.root)
        self.assertEqual(json.loads(out)["features"][0]["event"], "E00001")
        code, out, _ = run_cli(["audit", "status", "--feature", "E00042", "--json"], self.root)
        self.assertEqual((code, json.loads(out)["error"]["ref"]), (1, "event:E00042"))
        code, out, _ = run_cli(["audit", "show", "E00001"], self.root)
        self.assertEqual(code, 0)
        self.assertIn("# E00001 \u2013 Family discount", out)
        self.assertIn("status: partial", out)
        self.assertIn("E00001.R1: planned", out)
        code, out, _ = run_cli(["audit", "show", "E00001", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "get"), [])
        self.assertEqual(doc["data"]["status"], "partial")
        self.assertEqual(run_cli(["audit", "show", "E00042"], self.root)[0], 1)


class ReviewOnlyTests(AuditBase):
    def test_feature_with_a_reviewed_rule_is_done(self):
        """[status-28] A rule verified by review only does not keep a feature open; the index names how it is verified."""
        self.create()
        self.set_spec("fees", rules=[rule("fees-%d" % n, status="implemented", verify="review" if n == 2 else "test")
                                     for n in range(1, 5)],
                      rationale=[("fees-1, fees-2, fees-3, fees-4", "x", "stated", "E00001")])
        self.set_spec("members", rules=[rule("members-1", status="implemented")],
                      rationale=[("members-1", "x", "derived", "E00001")])
        self.assertEqual(run_cli(["index"], self.root)[0], 0)
        feature = json.loads(read(self.audit_dir / "index.json"))["features"][0]
        self.assertEqual(feature["status"], "done")
        verify = {r["id"]: r["verify"] for r in feature["rules"]}
        self.assertEqual(verify["fees-2"], "review")
        self.assertEqual({v for r, v in verify.items() if r != "fees-2"}, {"test"})


class IndexTests(AuditBase):
    def test_index_is_deterministic_and_valid(self):
        """[data-85][api-41] The index has no timestamps, is identical on every run and validates against its schema."""
        self.create()
        path = self.audit_dir / "index.json"
        first = read(path)
        self.assertEqual(run_cli(["index"], self.root)[0], 0)
        self.assertEqual(read(path), first)
        doc = json.loads(first)
        self.assertEqual(validator.validate_named(doc, "audit-index"), [])
        self.assertNotIn("generatedAt", first)
        self.assertEqual(doc["blueprintRoot"], ".")
        self.assertEqual(list(doc), ["schema", "schemaVersion", "blueprintRoot", "features", "architecture",
                                     "baselines", "rebuilds", "rulesWithoutOrigin", "summary"])
        self.assertEqual(doc["rulesWithoutOrigin"], ["fees-1"])   # fees-4 is named by a requirement (covered)
        self.assertTrue(read(self.audit_dir / "index.md").startswith("# Audit index"))

    def test_rules_carry_rationale_and_reverse_requirements(self):
        """[data-85][data-33] Every rule object has its rationale and the requirements that name it."""
        self.create()
        feature = json.loads(read(self.audit_dir / "index.json"))["features"][0]
        by_id = {r["id"]: r for r in feature["rules"]}
        self.assertEqual(by_id["fees-2"]["requirements"], ["E00001.R1"])
        self.assertEqual(by_id["fees-2"]["rationale"], "Keep large families.")
        self.assertEqual(by_id["members-1"]["rationale"], "Needed for the discount.")
        self.assertEqual((by_id["fees-3"]["spec"], by_id["fees-3"]["anchor"]), (".amber/behavior/fees/spec.md", "fees-3"))

    def test_user_wording_never_in_index(self):
        """[data-F5][data-85] The index and its Markdown view contain no sentence of the request."""
        self.create()
        for name in ("index.json", "index.md"):
            text = read(self.audit_dir / name)
            self.assertNotIn("twenty percent", text)
            self.assertNotIn("too expensive", text)

    def test_stale_index_is_a_warning(self):
        """[data-90][data-86] A hand-edited or missing audit index is a warning; index repairs it."""
        self.create()
        index = self.audit_dir / "index.json"
        write(index, read(index).replace('"partial": 1', '"partial": 5'))
        code, errors, warnings, doc = self.validate_codes()
        self.assertEqual(errors, [])
        self.assertIn("index-stale", warnings)
        self.assertTrue(any("index.json" in w["message"] for w in doc["warnings"]))
        run_cli(["index"], self.root)
        self.assertNotIn("index-stale", self.validate_codes()[2])
        index.unlink()
        self.assertIn("index-stale", self.validate_codes()[2])

    def test_empty_audit_index(self):
        """[data-85][data-90] A blueprint without events has an empty, valid index."""
        doc = json.loads(read(self.audit_dir / "index.json"))
        self.assertEqual((doc["features"], doc["summary"]["features"]), ([], 0))
        self.assertEqual(validator.validate_named(doc, "audit-index"), [])


class ValidateTests(AuditBase):
    def test_created_event_validates(self):
        """[data-86] An event written by the CLI validates without errors."""
        self.create()
        code, errors, warnings, _ = self.validate_codes()
        self.assertEqual(errors, [])
        self.assertNotIn("index-stale", warnings)

    def test_requirement_rows_are_checked(self):
        """[data-86] Requirement rows must carry the event's ID, existing rules and a rule unless out of scope."""
        self.create()
        path = self.audit_dir / EVENT_FILE
        write(path, read(path).replace("| E00001.R2 |", "| E00009.R2 |").replace("| fees-2 |", "| fees-99 |", 1)
              .replace("| line 9 | members-1 |", "| line 9 | \u2014 |"))
        code, errors, _, _ = self.validate_codes()
        self.assertEqual(code, 1)
        for expected in ("event-requirement-id", "event-unknown-rule", "event-requirement-no-rules"):
            self.assertIn(expected, errors)

    def test_rules_without_origin_warning_counts_requirement_rules(self):
        """[data-85] A rule that only a requirement names (already covered) has an origin."""
        self.create()
        _, _, _, doc = self.validate_codes()
        text = " ".join(w["message"] for w in doc["warnings"] if w["code"] == "rule-without-origin")
        self.assertIn("fees-1", text)
        self.assertNotIn("fees-4", text)

    def test_unknown_rule_in_rationale_warns(self):
        """[data-33] A Rationale entry naming an unknown rule is a warning."""
        self.set_spec("members", rules=[rule("members-1")], rationale=[("members-1, members-9", "x", "derived", "E1")])
        self.assertIn("rationale-unknown-rule", self.validate_codes()[2])


if __name__ == "__main__":
    unittest.main()
