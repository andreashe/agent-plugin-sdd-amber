"""``validate``: every error and warning of section 8.1 that does not depend on later blocks."""
import json
import unittest

from helpers import DASH, ProjectTestCase, decision_text, read, rule, run_cli, spec_text, write

from sdd_amber.blueprint import config as cfg
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import validator


class ValidateBase(ProjectTestCase):
    def base(self, areas=("fees",)):
        """A valid blueprint: area fees with a rule, a planned rule, a fixed requirement and rationale."""
        self.make_blueprint(areas=areas)
        self.set_spec("fees", rules=[rule("fees-1", status="implemented"), rule("fees-2")],
                      fixed=[rule("fees-F1", "Exact format.", "planned")],
                      rationale=[("fees-1, fees-2, fees-F1", "Because.", "stated", "E00001")])
        self.reindex()

    def codes(self):
        code, errors, warnings, doc = self.validate_codes()
        return code, errors, warnings

    def assertError(self, code, errors=None):
        _, errs, _ = self.codes()
        self.assertIn(code, errs)

    def edit(self, path, old, new):
        text = read(path)
        self.assertIn(old, text)
        write(path, text.replace(old, new))


class BaselineTests(ValidateBase):
    def test_clean_blueprint_has_no_errors(self):
        """[api-8] A consistent blueprint passes validation with exit code 0, warnings do not fail it."""
        self.base()
        code, errors, warnings = self.codes()
        self.assertEqual((code, errors), (0, []))
        self.assertEqual(warnings, ["rule-without-origin"])

    def test_errors_exit_one(self):
        """[api-8][api-F2] Validation errors give exit code 1."""
        self.base()
        self.edit(self.spec_path("fees"), "| fees-1 | A rule. | implemented |", "| fees-1 | A rule. | doing |")
        code, errors, _ = self.codes()
        self.assertEqual(code, 1)
        self.assertIn("rule-status", errors)

    def test_json_form_validates_against_schema(self):
        """[api-39] The --json output validates against the shipped schema."""
        self.base()
        code, out, _ = run_cli(["validate", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "validate"), [])
        self.assertEqual(doc["result"], "pass")

    def test_text_output(self):
        """[api-2] Human output lists errors and warnings with codes and paths."""
        self.base()
        self.edit(self.spec_path("fees"), "| fees-1 | A rule. | implemented |", "| fees-1 | A rule. | doing |")
        code, out, _ = run_cli(["validate"], self.root)
        self.assertIn("validate: FAILED (1 errors", out)
        self.assertIn("error [rule-status]", out)
        self.assertIn("fees/spec.md:", out)


class ConfigErrorTests(ValidateBase):
    def test_config_missing(self):
        """[data-1] A .amber folder without amber.json is reported as an error."""
        self.base()
        (self.root / ".amber" / "amber.json").unlink()
        code, errors, _ = self.codes()
        self.assertEqual((code, errors), (1, ["config-missing"]))

    def test_config_json_and_types(self):
        """[data-58] amber.json that is not JSON, lacks formatVersion or has wrong types is an error."""
        self.base()
        path = self.root / ".amber" / "amber.json"
        write(path, "{ nope")
        self.assertEqual(self.codes()[1], ["config-json"])
        data = {"projectVersion": "0.0.0"}
        write(path, json.dumps(data))
        self.assertIn("config-format-version", self.codes()[1])
        write(path, json.dumps({"formatVersion": "1"}))
        self.assertIn("config-type", self.codes()[1])

    def test_model_alias(self):
        """[data-61] A model that is not an allowed alias is an error."""
        self.base()
        data = self.config()
        data["models"]["review"] = "claude-opus-4"
        self.save_config(data)
        self.assertIn("config-model", self.codes()[1])

    def test_too_new_format(self):
        """[data-71] A blueprint with a higher format version is reported and nothing else is checked."""
        self.base()
        data = self.config()
        data["formatVersion"] = 2
        self.save_config(data)
        self.assertEqual(self.codes()[1], ["format-too-new"])

    def test_outdated_format_warns(self):
        """[data-71] A lower format version is a warning that points to migrate."""
        self.base()
        data = self.config()
        data["formatVersion"] = 0
        self.save_config(data)
        _, errors, warnings = self.codes()
        self.assertIn("format-outdated", warnings)


class StructureTests(ValidateBase):
    def test_area_without_spec_or_decisions(self):
        """[data-6] An area or layer folder without spec.md or decisions/ is an error."""
        self.base()
        (self.root / ".amber" / "behavior" / "fees" / "spec.md").unlink()
        self.assertIn("spec-missing", self.codes()[1])
        import shutil
        shutil.rmtree(str(self.root / ".amber" / "behavior" / "fees" / "decisions"))
        self.assertIn("decisions-missing", self.codes()[1])

    def test_standard_areas(self):
        """[data-7] data, api and integrations must exist."""
        self.base()
        import shutil
        shutil.rmtree(str(self.root / ".amber" / "behavior" / "integrations"))
        _, errors, _ = self.codes()
        self.assertIn("standard-area-missing", errors)
        self.assertIn("overview-area-unknown", errors)

    def test_overview_mismatch(self):
        """[data-9] An area missing from the overview table, or listed without a folder, is an error."""
        self.base()
        (self.root / ".amber" / "behavior" / "extra").mkdir()
        write(self.root / ".amber" / "behavior" / "extra" / "spec.md", spec_text("extra"))
        (self.root / ".amber" / "behavior" / "extra" / "decisions").mkdir()
        self.assertIn("overview-area-missing", self.codes()[1])
        overview = self.root / ".amber" / "behavior" / "overview.md"
        self.edit(overview, "| fees |", "| ghost |")
        _, errors, _ = self.codes()
        self.assertIn("overview-area-unknown", errors)
        self.assertIn("overview-area-missing", errors)

    def test_layer_registration(self):
        """[data-60] A layer folder not in amber.json, or a registered layer without folder, is an error."""
        self.base()
        (self.root / ".amber" / "layers" / "newlayer" / "decisions").mkdir(parents=True)
        write(self.root / ".amber" / "layers" / "newlayer" / "spec.md", spec_text("newlayer", kind="layer"))
        self.assertIn("layer-unregistered", self.codes()[1])
        data = self.config()
        data["layers"].append("ghost")
        self.save_config(data)
        self.assertIn("layer-folder-missing", self.codes()[1])

    def test_id_naming(self):
        """[data-4] Folder names must follow the ID pattern and be unique across areas and layers."""
        self.base()
        (self.root / ".amber" / "behavior" / "Bad_Name").mkdir()
        self.assertIn("id-invalid", self.codes()[1])
        (self.root / ".amber" / "behavior" / "Bad_Name").rmdir()
        (self.root / ".amber" / "behavior" / "tech").mkdir()
        self.assertIn("id-not-unique", self.codes()[1])

    def test_spec_marker_and_sections(self):
        """[data-13] The marker must match the folder; missing sections are reported."""
        self.base()
        path = self.spec_path("fees")
        self.edit(path, "amber:area id=fees", "amber:area id=other")
        self.assertIn("spec-marker", self.codes()[1])
        write(path, spec_text("fees", marker=False))
        _, errors, warnings = self.codes()
        self.assertIn("spec-marker", warnings)
        write(path, read(path).replace("## Out of scope", "## Scope"))
        self.assertIn("spec-structure", self.codes()[2])


class RuleTableTests(ValidateBase):
    def test_columns(self):
        """[data-14] A rule table with wrong columns is an error."""
        self.base()
        self.edit(self.spec_path("fees"), "| ID | Rule | Status | Since | Verify | Decision |",
                  "| ID | Rule | Status | Since | Decision |")
        self.assertIn("table-columns", self.codes()[1])

    def test_duplicate_and_foreign_ids(self):
        """[data-15][data-16] Duplicate rule IDs and IDs that do not belong to the area are errors."""
        self.base()
        self.set_spec("fees", rules=[rule("fees-1"), rule("fees-1"), rule("members-2"), rule("fees-03"),
                                     rule("fees-F2")], fixed=[rule("fees-3")])
        _, errors, _ = self.codes()
        self.assertEqual(errors.count("rule-duplicate-id"), 1)
        self.assertEqual(errors.count("rule-id"), 4)

    def test_status_verify_since(self):
        """[data-17][data-18][data-19] Invalid status or Verify value, and a planned rule with a Since value."""
        self.base()
        self.set_spec("fees", rules=[rule("fees-1", status="almost"), rule("fees-2", verify="maybe"),
                                     rule("fees-3", since="unreleased")])
        _, errors, _ = self.codes()
        self.assertIn("rule-status", errors)
        self.assertIn("rule-verify", errors)
        self.assertIn("rule-since", errors)

    def test_shortcut_needs_shortcut_decision(self):
        """[data-20] A shortcut rule must reference a decision with status shortcut."""
        self.base()
        self.write_decision("fees", "D00001", status="accepted")
        self.write_decision("fees", "D00002", slug="second", status="shortcut")
        self.set_spec("fees", rules=[rule("fees-1", status="shortcut", decision="D00001")])
        self.reindex()
        self.assertIn("rule-shortcut-decision", self.codes()[1])
        self.set_spec("fees", rules=[rule("fees-1", status="shortcut", decision="D00001, D00002")])
        self.assertNotIn("rule-shortcut-decision", self.codes()[1])

    def test_removed_needs_decision(self):
        """[data-21] A removed rule without a decision is an error; one not struck through is a warning."""
        self.base()
        self.set_spec("fees", rules=[rule("fees-1", status="removed")])
        self.assertIn("rule-removed-decision", self.codes()[1])
        path = self.spec_path("fees")
        self.write_decision("fees", "D00001")
        self.set_spec("fees", rules=[rule("fees-1", status="removed", decision="D00001")])
        self.reindex()
        self.assertEqual(self.codes()[1], [])
        self.edit(path, "~~A rule.~~", "A rule.")
        self.assertIn("rule-strike", self.codes()[2])

    def test_unknown_decision_in_rule(self):
        """[data-44] A decision referenced by a rule that does not exist is an error."""
        self.base()
        self.set_spec("fees", rules=[rule("fees-1", decision="D00042")])
        self.assertIn("rule-decision-missing", self.codes()[1])

    def test_superseded_decision_warning(self):
        """[data-26] A non-removed rule that references a superseded decision is a warning."""
        self.base()
        self.write_decision("fees", "D00001", status="superseded by D00002")
        self.write_decision("fees", "D00002", slug="newer", supersedes="D00001")
        self.set_spec("fees", rules=[rule("fees-1", decision="D00001")])
        self.reindex()
        code, errors, warnings = self.codes()
        self.assertEqual(errors, [])
        self.assertIn("rule-superseded-decision", warnings)

    def test_long_spec(self):
        """[data-25] A spec.md above 300 lines is a warning."""
        self.base()
        self.set_spec("fees", rules=[rule("fees-1")], extra_lines=300)
        self.assertIn("spec-too-long", self.codes()[2])


class RationaleTests(ValidateBase):
    def test_missing_entry_and_unknown_rule(self):
        """[data-33] A rule without a Rationale entry and an entry naming an unknown rule are warnings."""
        self.base()
        self.set_spec("fees", rules=[rule("fees-1"), rule("fees-2")],
                      rationale=[("fees-1, fees-9", "Because.", "stated", "E00001")])
        _, _, warnings = self.codes()
        self.assertIn("rule-without-rationale", warnings)
        self.assertIn("rationale-unknown-rule", warnings)

    def test_removed_rules_need_no_entry(self):
        """[data-33] A removed rule does not need a rationale entry."""
        self.base()
        self.write_decision("fees", "D00001")
        self.set_spec("fees", rules=[rule("fees-1", status="removed", decision="D00001")])
        self.reindex()
        self.assertNotIn("rule-without-rationale", self.codes()[2])

    def test_basis_values(self):
        """[data-29] The basis must be stated, derived or not stated."""
        self.base()
        self.set_spec("fees", rules=[rule("fees-1")], rationale=[("fees-1", "x", "guessed", "E00001")])
        self.assertIn("rationale-basis", self.codes()[1])
        self.set_spec("fees", rules=[rule("fees-1")], rationale=[("fees-1", "\u2014", "not stated", "E00001")])
        self.assertEqual(self.codes()[1], [])


class DecisionTests(ValidateBase):
    def test_duplicate_ids_file_names_and_headers(self):
        """[data-44] Duplicate IDs, a file name that does not match the ID and missing header keys are errors."""
        self.base()
        self.write_decision("fees", "D00001", slug="one")
        self.write_decision("data", "D00001", slug="two")
        self.reindex()
        self.assertIn("decision-duplicate-id", self.codes()[1])
        (self.root / ".amber" / "behavior" / "data" / "decisions" / "D00001-two.md").unlink()
        write(self.root / ".amber" / "behavior" / "fees" / "decisions" / "D00001-one.md",
              decision_text("D00005", "Mismatch"))
        self.assertIn("decision-file-name", self.codes()[1])
        write(self.root / ".amber" / "behavior" / "fees" / "decisions" / "D00001-one.md",
              decision_text("D00001").replace("- Version: unreleased\n", ""))
        self.assertIn("decision-header", self.codes()[1])

    def test_status_origin_version(self):
        """[data-36] An invalid status, origin or version is an error."""
        self.base()
        self.write_decision("fees", "D00001", status="maybe", origin="robot", version="soon")
        self.reindex()
        _, errors, _ = self.codes()
        for code in ("decision-status", "decision-origin", "decision-version"):
            self.assertIn(code, errors)

    def test_supersede_links_both_directions(self):
        """[data-38] A supersede link that is not set in both directions is an error."""
        self.base()
        self.write_decision("fees", "D00001")
        self.write_decision("fees", "D00002", slug="b", supersedes="D00001")
        self.reindex()
        self.assertIn("supersede-link", self.codes()[1])
        self.write_decision("fees", "D00001", status="superseded by D00002")
        self.reindex()
        self.assertEqual(self.codes()[1], [])
        self.write_decision("fees", "D00002", slug="b")
        self.reindex()
        self.assertIn("supersede-link", self.codes()[1])

    def test_supersede_cycle(self):
        """[data-38] A supersede cycle is an error."""
        self.base()
        self.write_decision("fees", "D00001", status="superseded by D00002", supersedes="D00002")
        self.write_decision("fees", "D00002", slug="b", status="superseded by D00001", supersedes="D00001")
        self.reindex()
        self.assertIn("supersede-cycle", self.codes()[1])

    def test_empty_sections_warn(self):
        """[data-35] Empty decision sections are a warning."""
        self.base()
        path = self.write_decision("fees", "D00001")
        write(path, read(path).replace("Why.", ""))
        self.reindex()
        self.assertIn("decision-empty-section", self.codes()[2])


class GeneratedFileTests(ValidateBase):
    def test_stale_index(self):
        """[data-45] A stale or missing decisions/index.md is a warning."""
        self.base()
        self.write_decision("fees", "D00001")
        self.assertIn("index-stale", self.codes()[2])
        self.reindex()
        self.assertNotIn("index-stale", self.codes()[2])
        (self.root / ".amber" / "behavior" / "fees" / "decisions" / "index.md").unlink()
        self.assertIn("index-stale", self.codes()[2])

    def test_stale_readme_block(self):
        """[data-74] A stale generated README block is a warning that index fixes."""
        self.base()
        path = self.root / ".amber" / "README.md"
        self.edit(path, "- `fees` \u2013 fees things.", "- `fees` \u2013 old text.")
        self.assertIn("index-stale", self.codes()[2])
        self.reindex()
        self.assertNotIn("index-stale", self.codes()[2])

    def test_readme_length(self):
        """[data-72] A rulebook above 150 lines is a warning."""
        self.base()
        path = self.root / ".amber" / "README.md"
        write(path, read(path) + "\nmore\n" * 100)
        self.assertIn("readme-too-long", self.codes()[2])

    def test_reference_blocks_gitignore_requests(self):
        """[data-68] Missing reference blocks, .gitignore entries and requests.md are warnings."""
        self.base()
        (self.root / "CLAUDE.md").unlink()
        write(self.root / "AGENTS.md", "# no block here\n")
        write(self.root / ".amber" / ".gitignore", ".state/\n")
        (self.root / ".amber" / "inbox" / "requests.md").unlink()
        _, errors, warnings = self.codes()
        self.assertEqual(errors, [])
        self.assertEqual(warnings.count("reference-block"), 2)
        self.assertEqual(warnings.count("gitignore-entry"), 3)
        self.assertIn("requests-missing", warnings)
        (self.root / ".amber" / ".gitignore").unlink()
        self.assertIn("gitignore-missing", self.codes()[2])


class InboxTests(ValidateBase):
    QUESTION = "## %s [fees] Title?\n- Select: %s\n- Context: c\n- Evidence: e\n%s- Suggested: \u2014\n- Answer: %s\n"

    def questions(self, text):
        write(self.root / ".amber" / "inbox" / "questions.md", text)

    def test_duplicate_ids_and_counter(self):
        """[data-57] Duplicate question IDs and an ID higher than the counter are errors."""
        self.base()
        data = self.config()
        data["counters"]["question"] = 1
        self.save_config(data)
        block = self.QUESTION % ("Q1", "text", "", "")
        self.questions(block + "\n" + block + "\n" + (self.QUESTION % ("Q2", "text", "", "")))
        _, errors, _ = self.codes()
        self.assertIn("question-duplicate-id", errors)
        self.assertIn("question-counter", errors)

    def test_select_and_options(self):
        """[data-57] A missing or invalid Select, bad option keys and a text question with options are errors."""
        self.base()
        data = self.config()
        data["counters"]["question"] = 9
        self.save_config(data)
        opts = "- Options:\n  - a: x\n  - b: y\n"
        self.questions(self.QUESTION % ("Q1", "several", opts, ""))
        self.assertIn("question-select", self.codes()[1])
        self.questions(self.QUESTION.replace("- Select: %s\n", "") % ("Q1", opts, ""))
        self.assertIn("question-select", self.codes()[1])
        self.questions(self.QUESTION % ("Q1", "one", "- Options:\n  - a: x\n  - c: y\n", ""))
        self.assertIn("question-options", self.codes()[1])
        self.questions(self.QUESTION % ("Q1", "text", opts, ""))
        self.assertIn("question-options", self.codes()[1])
        self.questions(self.QUESTION % ("Q1", "one", opts, "b"))
        self.assertEqual(self.codes()[1], [])

    def test_unnumbered_questions_are_allowed(self):
        """[data-66] A question written as Q? is waiting for its number and is not an error."""
        self.base()
        self.questions(self.QUESTION % ("Q?", "text", "", ""))
        self.assertEqual(self.codes()[1], [])

    def test_invalid_answer_warns(self):
        """[data-52] An answer that does not match the grammar is a warning."""
        self.base()
        data = self.config()
        data["counters"]["question"] = 1
        self.save_config(data)
        self.questions(self.QUESTION % ("Q1", "one", "- Options:\n  - a: x\n  - b: y\n", "a, b"))
        code, errors, warnings = self.codes()
        self.assertEqual(errors, [])
        self.assertIn("answer-invalid", warnings)

    def test_malformed_header_warns(self):
        """[data-57] An inbox file with a malformed header is a warning."""
        self.base()
        write(self.root / ".amber" / "inbox" / "finding.md", "---\nsource: robot\nkind: note\n---\ntext\n")
        write(self.root / ".amber" / "inbox" / "fine.md", "---\nsource: extract\ndate: 2026-12-21\nkind: finding\nareas:\n---\ntext\n")
        write(self.root / ".amber" / "inbox" / "human.md", "# a human note\n")
        _, errors, warnings = self.codes()
        self.assertEqual(errors, [])
        self.assertEqual(warnings.count("inbox-header"), 3)


class GoldenAuditTests(ValidateBase):
    def test_golden_case(self):
        """[data-92] A golden case with an invalid case.json or missing files is an error."""
        self.base()
        case = self.root / ".amber" / "behavior" / "fees" / "examples" / "basic"
        write(case / "case.json", json.dumps({"description": "d", "rules": ["fees-1"], "input": "in.csv",
                                             "expected": "out.xml", "compare": "text"}))
        write(case / "in.csv", "a\n")
        self.assertIn("golden-case", self.codes()[1])
        write(case / "out.xml", "<a/>")
        self.assertEqual(self.codes()[1], [])
        write(case / "case.json", json.dumps({"description": "d", "compare": "fuzzy"}))
        self.assertIn("golden-case", self.codes()[1])
        write(case / "case.json", "{ not json")
        self.assertIn("golden-case", self.codes()[1])

    def event(self, number, kind="feature", slug="x", rules="fees-1", decisions=DASH, comparison=DASH, relates=DASH):
        text = ("# E%05d \u2013 Title\n\n- Kind: %s\n- Date: 2026-12-21\n- Source: prompt\n- Areas: fees\n- Rules: %s\n"
                "- Decisions: %s\n- Comparison: %s\n- Relates to: %s\n\n## Summary\nx\n\n## Business reason\nx\n\n"
                "## Requirements\n| ID | Requirement | Reason | From source | Rules |\n|---|---|---|---|---|\n\n"
                "## Readiness\nx\n\n## Derived rules\n| Rule | Text when recorded |\n|---|---|\n\n## Assumptions\nNone.\n"
                % (number, kind, rules, decisions, comparison, relates))
        path = self.root / ".amber" / "audit" / ("E%05d-%s-%s.md" % (number, kind, slug))
        write(path, text)
        return path

    def test_event_references(self):
        """[data-86] An event that names a missing rule, decision, comparison or related event is an error."""
        self.base()
        self.event(1, rules="fees-1, fees-99", decisions="D00042", comparison="A00007", relates="E00009")
        _, errors, _ = self.codes()
        for code in ("event-unknown-rule", "event-unknown-decision", "event-unknown-comparison",
                     "event-unknown-related"):
            self.assertIn(code, errors)

    def test_event_duplicates_and_format(self):
        """[data-86] A duplicate event ID and an event that does not match its format are errors."""
        self.base()
        self.event(1, slug="a")
        self.event(1, slug="b")
        self.assertIn("event-duplicate-id", self.codes()[1])
        write(self.root / ".amber" / "audit" / "E00002-feature-c.md", "# E00002 \u2013 T\n\nno header\n")
        _, errors, _ = self.codes()
        self.assertIn("event-header", errors)
        self.assertIn("event-kind", errors)

    def test_feature_change_needs_relates(self):
        """[data-83] A feature-change event must name the event it relates to."""
        self.base()
        self.event(1)
        self.event(2, kind="feature-change", slug="c")
        self.assertIn("event-relates", self.codes()[1])

    def test_rules_without_origin(self):
        """[data-85] Non-removed behavior rules that no event mentions are reported as warnings."""
        self.base()
        self.event(1, rules="fees-1")
        code, errors, warnings = self.codes()
        doc = self.validate_codes()[3]
        orphan = [w for w in doc["warnings"] if w["code"] == "rule-without-origin" and "fees-2" in w["refs"]]
        self.assertEqual(len(orphan), 1)
        self.assertNotIn("fees-1", orphan[0]["refs"])

    def test_comparison_checks(self):
        """[data-87] A comparison without an event, a winner without decision and a decision linking a missing comparison."""
        self.base()
        comparison = self.root / ".amber" / "layers" / "tech" / "comparisons" / "A00001"
        write(comparison / "result.md", "# Result\n\n- Winner: b\n- Decision: D00042\n")
        _, errors, _ = self.codes()
        self.assertIn("comparison-no-event", errors)
        self.assertIn("comparison-winner-decision", errors)
        path = self.write_decision("fees", "D00001")
        write(path, read(path) + "\nSee .amber/layers/tech/comparisons/A00005/result.md\n")
        self.reindex()
        self.assertIn("decision-comparison-missing", self.codes()[1])


class OwnShapeTests(ValidateBase):
    def test_no_blueprint_cannot_run(self):
        """[api-10] Without a blueprint the command could not run: exit code 2 and no .amber is created."""
        lonely = self.tmp / "lonely"
        lonely.mkdir()
        code, out, err = run_cli(["validate"], lonely)
        self.assertEqual(code, 2)
        self.assertIn("no blueprint", err)
        code, out, _ = run_cli(["validate", "--json"], lonely)
        doc = json.loads(out)
        self.assertEqual(code, 2)
        self.assertEqual(doc["error"]["code"], "no-blueprint")
        self.assertFalse((lonely / ".amber").exists())


if __name__ == "__main__":
    unittest.main()
