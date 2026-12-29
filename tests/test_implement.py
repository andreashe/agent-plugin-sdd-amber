"""Implement: preconditions, scope, run state and loop (5.12, 8.4, 8.6.1)."""
import json
import os
import subprocess
import sys
import unittest

from helpers import ROOT, read, rule, run_cli, write
from implement_fixture import ImplementBase

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.implement import steps as steps_mod
from sdd_amber.machine import validator
from sdd_amber.rebuild_config import preconditions
from sdd_amber.runs import clock


def question(qid, area, title, context="Context.", answer=""):
    return ("## %s [%s] %s\n- Select: text\n- Context: %s\n- Evidence: none\n- Suggested: none\n- Answer: %s\n"
            % (qid, area, title, context, answer))


class PreconditionTests(ImplementBase):
    def setUp(self):
        super().setUp()
        config = self.config()
        config["counters"] = dict(config.get("counters") or {}, question=9)
        self.save_config(config)

    def assert_refused(self, *args, fragment, code=1):
        before = self.state_path().is_file()
        c, doc, err = self.iimpl("start", *args)
        self.assertEqual(c, code, (doc, err))
        self.assertIn(fragment, doc["error"]["message"])
        self.assertEqual(self.state_path().is_file(), before)
        self.assertFalse((self.root / ".amber" / "progress.json").exists())
        self.assertIsNone(self.lock_lines())
        return doc

    def test_rule_with_an_open_question_is_left_out(self):
        """[implement-40] Without a selection the rule a question is about is left out and named; the rest is built."""
        write(self.root / ".amber" / "inbox" / "questions.md",
              "# Questions\n\n" + question("Q1", "fees", "Rounding of fees-2", "Which rounding for the discount?"))
        summary = self.start()["summary"]
        self.assertEqual(summary["rules"], ["fees-1", "fees-F1", "members-1"])
        self.assertIn({"rule": "fees-2", "reason": "Q1 in inbox/questions.md is not answered"}, summary["skipped"])

    def test_unanswered_question_blocks_an_explicit_selection(self):
        """[implement-40] [implement-6] A question about a rule that was selected by name stops the start."""
        write(self.root / ".amber" / "inbox" / "questions.md",
              "# Questions\n\n" + question("Q1", "fees", "Rounding of fees-2", "Which rounding for the discount?"))
        self.assert_refused("fees-1", "fees-2", fragment="Q1 (fees-2)")
        self.assert_refused("--feature", self.event, fragment="Q1 (fees-2)")

    def test_unanswered_question_naming_the_feature_event_blocks_the_start(self):
        """[implement-40] A question of an area of the scope that names the feature's event concerns the scope."""
        write(self.root / ".amber" / "inbox" / "questions.md",
              "# Questions\n\n" + question("Q1", "members", "Open point", "Concerns %s as a whole." % self.event))
        self.assert_refused(fragment="Q1 (%s)" % self.event)

    def test_questions_that_do_not_concern_the_scope_are_ignored(self):
        """[implement-40] An answered question, an unrelated one, and an event named in another area do not block."""
        write(self.root / ".amber" / "inbox" / "questions.md", "# Questions\n\n" + "\n".join([
            question("Q1", "fees", "About fees-2", answer="skip"),
            question("Q2", "fees", "About something else"),
            question("Q3", "other", "Event %s in a foreign area" % self.event)]))
        self.start()

    def test_question_about_a_rule_outside_the_scope_is_ignored(self):
        """[implement-40] [implement-3] A question about a rule that is not in the narrowed scope does not block."""
        write(self.root / ".amber" / "inbox" / "questions.md",
              "# Questions\n\n" + question("Q1", "members", "Rule members-1 is unclear"))
        self.start("--area", "fees")

    def test_event_without_recorded_readiness_blocks_an_explicit_selection(self):
        """[implement-2] A rule of a feature whose readiness is not recorded cannot be selected."""
        event = self.make_inbox_event("Not recorded.", rules=("fees-1",))
        self.assert_refused("fees-1", fragment="fees-1")
        self.assert_refused("--feature", event, fragment="fees-1")

    def test_failed_readiness_point_blocks_and_default_scope_leaves_it_out(self):
        """[implement-2] [implement-3] A failed readiness point blocks an explicit selection; without arguments the
        rule is left out and reported."""
        self.make_inbox_event("1. result: ok\n2. error behavior: not passed", rules=("fees-1",))
        self.assert_refused("fees-1", fragment="did not pass")
        doc = self.start()
        self.assertEqual(doc["summary"]["rules"], ["fees-2", "fees-F1", "members-1"])
        self.assertIn("fees-1", [s["rule"] for s in doc["summary"]["skipped"]])

    def test_inbox_feature_with_a_passed_readiness_check_is_ready(self):
        """[implement-2] A feature from the inbox whose Readiness section shows no failure is ready."""
        self.make_inbox_event("All nine points are settled; defaults: fee rounds to cents.", rules=("fees-1",))
        doc = self.start("fees-1")
        self.assertEqual(doc["summary"]["rules"], ["fees-1"])

    def test_failed_in_a_sentence_is_not_a_failed_point(self):
        """[implement-20] The word 'failed' inside a sentence about error behavior does not fail the readiness check."""
        self.make_inbox_event("1. Errors and edges: a failed write ends with a non-zero status.\n"
                              "2. Result: concrete.", rules=("fees-1",))
        self.assertEqual(self.start("fees-1")["summary"]["rules"], ["fees-1"])

    def test_marker_forms_fail_the_readiness_check(self):
        """[implement-20] A line starting with a marker, a labelled marker or an unticked box fails the check."""
        for text in ("Not ready: edge case missing", "- Errors: failed", "- [ ] permissions"):
            event = self.make_inbox_event(text, rules=("fees-1",))
            self.assert_refused("fees-1", fragment="did not pass")

    def test_missing_test_command_is_chosen_from_the_technology_layer(self):
        """[implement-29] Without a testCommand the run takes the language of layers/tech, and stores it."""
        config = self.config()
        config["testCommand"] = None
        config["testPaths"] = []
        self.save_config(config)
        write(self.root / ".amber" / "layers" / "tech" / "spec.md",
              "# Tech\n\n<!-- amber:layer id=tech -->\n\n## Rules\n| ID | Rule | Status | Since | Verify | Decision |\n"
              "|---|---|---|---|---|---|\n| tech-1 | The application is written in Go. | planned | \u2014 | review | \u2014 |\n")
        from sdd_amber.init import testsetup
        result = testsetup.configure(self.root, use_tech_layer=True)
        self.assertEqual(result["testCommand"], ["go", "test", "./..."])
        self.assertTrue(result["trusted"])
        self.assertEqual(self.config()["testCommand"], ["go", "test", "./..."])

    def test_rule_without_any_event_is_not_ready(self):
        """[implement-2] Rules planned outside resolve belong to no feature: refused when named, ignored by default."""
        self.set_spec("fees", rules=[rule("fees-1", "A child pays 30 EUR per year."),
                                     rule("fees-2", "Families get 20% off."),
                                     rule("fees-3", "A loose rule.")], fixed=[rule("fees-F1", "Shown in EUR.")])
        self.reindex()
        self.assert_refused("fees-3", fragment="belongs to no feature event")
        doc = self.start()
        self.assertNotIn("fees-3", doc["summary"]["rules"])
        self.assertIn("fees-3", [s["rule"] for s in doc["summary"]["skipped"]])

    def test_rebuild_in_progress(self):
        """[implement-40] A rebuild in progress stops the start."""
        write(self.root / ".amber" / "rebuild-state.json", json.dumps({"state": "paused"}))
        self.assert_refused(fragment="a rebuild is in progress (paused)")

    def test_no_test_command(self):
        """[implement-40] Without a test command there is no start."""
        config = self.config()
        config["testCommand"] = None
        self.save_config(config)
        self.assert_refused(fragment="no testCommand")

    def test_validation_errors(self):
        """[implement-40] A blueprint that does not validate stops the start."""
        write(self.root / ".amber" / "behavior" / "fees" / "spec.md", "broken\n")
        self.assert_refused(fragment="validate reports")

    def test_all_failures_are_reported_together(self):
        """[implement-6] Every failed precondition appears in one message and nothing is changed."""
        config = self.config()
        config["testCommand"] = None
        self.save_config(config)
        write(self.root / ".amber" / "rebuild-state.json", json.dumps({"state": "running"}))
        doc = self.assert_refused(fragment="no testCommand")
        self.assertIn("a rebuild is in progress", doc["error"]["message"])
        self.assertEqual(doc["error"]["code"], "preconditions")

    def test_nothing_to_implement(self):
        """[implement-6] An empty scope is a failed precondition."""
        self.assert_refused("--area", "fees", "members-1", fragment="no planned rule of a ready feature")

    def test_unknown_selection(self):
        """[implement-6] Unknown areas, rules and features are refused."""
        self.assert_refused("--area", "nothing", fragment="no area named nothing")
        self.assert_refused("fees-99", fragment="no rule or fixed requirement fees-99")
        self.assert_refused("--feature", "E09999", fragment="no feature event E09999")

    def test_rule_that_is_not_planned(self):
        """[implement-6] A named rule that is already implemented is refused."""
        self.set_spec("fees", rules=[rule("fees-1", "A child pays 30 EUR per year.", status="implemented"),
                                     rule("fees-2", "Families get 20% off.")], fixed=[])
        self.assert_refused("fees-1", fragment="fees-1 is implemented, not planned")


class ScopeTests(ImplementBase):
    def test_default_scope_is_every_planned_rule_of_ready_features(self):
        """[implement-3] [implement-4] No arguments: all planned testable rules, areas ordered, review rules left out."""
        doc = self.start()
        self.assertEqual(doc["summary"]["areas"], ["fees", "members"])
        self.assertEqual(doc["summary"]["rules"], ["fees-1", "fees-2", "fees-F1", "members-1"])
        self.assertEqual([s["rule"] for s in doc["summary"]["skipped"]], ["members-2"])
        state = self.state()
        self.assertEqual(state["scope"], [{"ref": "event:%s" % self.event}])
        self.assertEqual(sorted(state["rules"]), ["fees-1", "fees-2", "fees-F1", "members-1"])
        self.assertEqual(doc["step"]["label"], "2 red")

    def test_area_narrows_the_scope(self):
        """[implement-3] --area keeps only that area."""
        doc = self.start("--area", "members")
        self.assertEqual(doc["summary"]["areas"], ["members"])
        self.assertEqual(self.state()["scope"], [{"ref": "area:members"}])

    def test_rule_ids_narrow_the_scope(self):
        """[implement-3] A list of rule IDs builds exactly those rules."""
        doc = self.start("fees-2", "members-1")
        self.assertEqual(doc["summary"]["rules"], ["fees-2", "members-1"])
        self.assertEqual(self.state()["scope"], [{"ref": "rule:fees-2"}, {"ref": "rule:members-1"}])

    def test_feature_includes_feature_change_events(self):
        """[implement-3] --feature takes the rules of the feature and of its feature-change events."""
        self.set_spec("fees", rules=[rule("fees-1", "A child pays 30 EUR per year.", status="implemented"),
                                     rule("fees-2", "Families get 20% off.", status="implemented"),
                                     rule("fees-3", "A third rule."), rule("fees-4", "A fourth rule.")],
                      fixed=[rule("fees-F1", "Fees are shown in EUR.", status="implemented")])
        self.set_spec("members", rules=[rule("members-1", "A family shares a billing address.",
                                             status="implemented"),
                                        rule("members-2", "Member names are shown politely.", status="implemented",
                                             verify="review")])
        change = self.make_event(["fees-3"], kind="feature-change", title="Fee change", relates=self.event,
                                 requirements=[{"text": "A third fee condition exists.", "reason": None,
                                                "from": None, "type": "rule", "rules": ["fees-3"]}])
        other = self.make_event(["fees-4"], title="Other", requirements=[
            {"text": "A fourth fee condition exists.", "reason": None, "from": None, "type": "rule",
             "rules": ["fees-4"]}])
        self.reindex()
        doc = self.start("--feature", self.event)
        self.assertEqual(doc["summary"]["rules"], ["fees-3"])
        self.assertEqual(doc["summary"]["events"], [change])
        self.iimpl("abort")
        doc = self.start("--feature", other)
        self.assertEqual(doc["summary"]["rules"], ["fees-4"])

    def test_filters_combine_as_an_intersection(self):
        """[implement-3] --area and rule IDs together keep only rules of that area."""
        doc = self.start("fees-1", "members-1", "--area", "members")
        self.assertEqual(doc["summary"]["rules"], ["members-1"])

    def test_layer_rules_are_not_built(self):
        """[implement-3] A planned rule of a layer is reported as left out."""
        self.set_spec("tech", rules=[rule("tech-1", "Written in Python.")])
        doc = self.start()
        self.assertNotIn("tech-1", doc["summary"]["rules"])

    def test_dependency_order_follows_rebuild_config(self):
        """[implement-4] The areas are ordered like the build order of rebuild-config."""
        self.set_spec("api", rules=[rule("api-1", "An api rule.")])
        self.set_spec("data", rules=[rule("data-1", "A data rule.")])
        self.make_event(["api-1", "data-1"], title="Api and data", requirements=[
            {"text": "The interface exists.", "reason": None, "from": None, "type": "rule", "rules": ["api-1"]},
            {"text": "The storage exists.", "reason": None, "from": None, "type": "rule", "rules": ["data-1"]}])
        self.reindex()
        doc = self.start()
        self.assertEqual(doc["summary"]["areas"], ["data", "fees", "members", "api"])
        self.assertEqual([s["label"] for s in self.state()["steps"]][1:4], ["2 red", "3 green", "4 promote"])
        self.assertEqual(self.state()["buildOrder"], ["data", "fees", "members", "api"])


class RunTests(ImplementBase):
    def test_run_state_and_steps(self):
        """[implement-4] [implement-16] The run state has the fixed schema; the steps are known from the start."""
        self.start()
        state = self.state()
        self.assertEqual(validator.validate_named(state, "implement-state"), [])
        self.assertEqual([(s["label"], s["state"]) for s in state["steps"]],
                         [("0 setup", "done"), ("2 red", "pending"), ("3 green", "pending"), ("4 promote", "pending"),
                          ("2 red", "pending"), ("3 green", "pending"), ("4 promote", "pending"),
                          ("5 docs", "pending"), ("done", "pending")])
        progress = self.assert_progress_valid()
        self.assertEqual(progress["run"]["kind"], "implement")
        self.assertEqual(progress["counts"]["steps"], {"done": 1, "total": 9})
        phases = {p["id"]: p["state"] for p in progress["phases"]}
        self.assertEqual(phases["arch-variants"], "skipped")
        self.assertEqual(phases["pause"], "skipped")
        self.assertEqual(phases["setup"], "done")
        self.assertEqual(progress["percent"]["rules"], 0)
        self.assertEqual(len(progress["phases"]), 14)

    def test_next_names_agent_model_and_instruction(self):
        """[implement-7] [implement-9] The steps name the plugin agents, the configured models and instruction files."""
        self.start()
        red = self.inext()
        self.assertEqual((red["agent"], red["model"]), ("sdd-amber:amber-test-writer", "sonnet"))
        self.assertTrue(red["instruction"].endswith("skills/implement/steps/red.md"))
        self.assertEqual(red["step"]["area"], "fees")
        self.assertEqual([r["id"] for r in red["inputs"]["rules"]], ["fees-1", "fees-2", "fees-F1"])
        self.assertEqual(red["then"], "sdd-amber implement advance")
        self.assertEqual(steps_mod.INSTRUCTION_FILES, ["docs.md", "fix.md", "green.md", "red.md", "review.md", "strengthen.md",
                                                       "tools.md"])
        self.assertEqual(self.progress()["current"]["agent"], "amber-test-writer")

    def test_models_come_from_amber_json_at_the_start(self):
        """[implement-7] The models of the steps are taken from amber.json when the run starts."""
        config = self.config()
        config["models"].update({"tests": "haiku", "implement": "inherit"})
        self.save_config(config)
        self.start()
        red = self.inext()
        self.assertEqual(red["model"], "haiku")
        self.play(red)
        self.iadvance(0)
        green = self.inext()
        self.assertIsNone(green["model"])
        self.assertEqual(green["modelAlias"], "inherit")

    def test_happy_path(self):
        """[implement-7] [implement-8] [implement-9] [implement-10] [implement-11] [implement-16] [implement-17]
        Red, green, promote per area, docs, done; rules implemented; lock entries added and removed."""
        self.start()
        seen = []
        doc = None
        for _ in range(40):
            doc = self.inext()
            self.assert_progress_valid()
            if doc["status"] != "running":
                break
            seen.append((doc["step"]["label"], doc["step"]["area"]))
            self.play(doc)
            self.clock.advance(20)
            code, adv = self.iadvance()
            self.assertEqual(code, 0, adv)
            self.assert_progress_valid()
            if doc["step"]["id"] == "red":
                first = doc["inputs"]["rules"][0]["id"]
                self.assertIn("tests/test_%s.py" % doc["step"]["area"], self.lock_lines())
                self.assertEqual(self.state()["rules"][first]["state"], "red")
                self.assertEqual(self.rule_status(first), "planned")
            if doc["step"]["id"] == "docs":
                self.assertEqual(self.lock_lines(), ["tests/test_fees.py", "tests/test_members.py"])
        self.assertEqual(seen, [("2 red", "fees"), ("3 green", "fees"), ("2 red", "members"), ("3 green", "members"),
                                ("5 docs", None)])
        self.assertEqual(doc["status"], "done")
        for rule_id in ("fees-1", "fees-2", "fees-F1", "members-1"):
            self.assertEqual(self.rule_status(rule_id), "implemented", rule_id)
        self.assertEqual(self.rule_status("members-2"), "planned")
        self.assertIsNone(self.lock_lines())
        self.assertEqual(doc["summary"]["implemented"], ["fees-1", "fees-2", "fees-F1", "members-1"])
        self.assertEqual(doc["summary"]["features"], [{"id": self.event, "from": "planned", "to": "partial"}])
        progress = self.assert_progress_valid()
        self.assertEqual(progress["run"]["state"], "done")
        self.assertEqual(progress["percent"], {"steps": 100, "rules": 100})
        self.assertEqual(progress["counts"]["areas"], {"done": 2, "total": 2, "blocked": 0})
        self.assertEqual(self.validate_codes()[1], [])

    def run_until_step(self, label):
        for _ in range(30):
            doc = self.inext()
            if doc["step"] and doc["step"]["label"] == label:
                return doc
            self.play(doc)
            code, _ = self.iadvance()
            self.assertEqual(code, 0)
        self.fail("step %s not reached" % label)

    def test_promote_changes_the_status_like_rules_promote(self):
        """[implement-10] The promote step sets implemented/unreleased exactly like `rules promote`."""
        self.start("--area", "fees")
        doc = self.inext()
        self.play(doc)
        self.iadvance(0)
        doc = self.inext()
        self.play(doc)
        self.iadvance(0)
        self.assertEqual(self.rule_status("fees-1"), "planned")
        doc = self.inext()
        self.assertTrue(doc["gate"]["passed"])
        self.assertEqual(sorted(doc["gate"]["data"]["promoted"]), ["fees-1", "fees-2", "fees-F1"])
        self.assertIn("| implemented | unreleased |", read(self.root / ".amber" / "behavior" / "fees" / "spec.md"))
        self.assertEqual(doc["step"]["label"], "5 docs")
        self.assertEqual(doc["step"]["state"], "running")

    def test_only_green_rules_are_promoted(self):
        """[implement-10] A rule whose test fails when promote runs stays planned and the step fails."""
        self.start("--area", "fees")
        for _ in range(2):
            self.play(self.inext())
            self.iadvance(0)
        self.cases[self.case_name("fees-2")] = "failed"
        self.write_results()
        c, doc, _ = self.iimpl("next")
        self.assertEqual(c, 0)
        self.assertFalse(doc["gate"]["passed"])
        self.assertIn("fees-2", doc["gate"]["failure"])
        self.assertEqual(self.rule_status("fees-1"), "implemented")
        self.assertEqual(self.rule_status("fees-2"), "planned")
        self.assertEqual(self.state()["rules"]["fees-1"]["state"], "done")
        self.assertEqual(self.state()["rules"]["fees-2"]["state"], "red")

    def test_status_command(self):
        """[implement-16] `implement status` prints the progress document; without a run it fails."""
        c, doc, err = self.iimpl("status")
        self.assertEqual(c, 2, (doc, err))
        self.start()
        c, doc, _ = self.iimpl("status")
        self.assertEqual((c, doc["run"]["kind"], doc["stalled"]), (0, "implement", False))
        self.assertIn("rules", doc)
        c, out, _ = run_cli(["implement", "status"], self.root)
        self.assertIn("implement running", out)
        self.assertIn("steps 1/9", out)

    def test_stalled_detection(self):
        """[implement-16] A running run without an update for longer than expected is reported as stalled."""
        self.start()
        self.clock.advance(60 * 60)
        c, doc, _ = self.iimpl("status")
        self.assertTrue(doc["stalled"])
        c, out, _ = run_cli(["implement", "status"], self.root)
        self.assertIn("STALLED", out)

    def test_durations_exclude_pauses(self):
        """[implement-16] Step durations do not count the time a run was paused."""
        self.start("--area", "fees")
        doc = self.inext()
        self.clock.advance(30)
        self.iimpl("pause")
        self.clock.advance(3600)
        self.iimpl("resume")
        self.play(doc)
        self.clock.advance(30)
        self.iadvance(0)
        self.assertEqual(self.state()["steps"][1]["durationSeconds"], 60)


class GateTests(ImplementBase):
    def at_red(self, *args):
        self.start(*args)
        return self.inext()

    def to_green(self, area="fees"):
        self.at_red("--area", area)
        self.do_red(area)
        self.iadvance(0)
        self.inext()

    def test_red_needs_a_tagged_test_for_every_rule(self):
        """[implement-7] A rule without a tagged test fails the red gate."""
        self.at_red("--area", "fees")
        self.do_red("fees", ["fees-1", "fees-2"])
        code, adv = self.iadvance(1)
        self.assertIn("fees-F1", adv["gate"]["failure"])
        self.assertIn("without a tagged test", adv["gate"]["failure"])
        self.assertIsNone(self.lock_lines())
        self.assertEqual(self.state()["steps"][1]["state"], "failed")
        self.assert_progress_valid()

    def test_red_fails_when_a_test_passes_without_code(self):
        """[implement-7] A tagged test that passes before the code exists is invalid."""
        self.at_red("--area", "fees")
        self.do_red("fees")
        self.cases[self.case_name("fees-1")] = "passed"
        self.write_results()
        code, adv = self.iadvance(1)
        self.assertIn("pass without code", adv["gate"]["failure"])
        self.assertIn("fees-1", adv["gate"]["failure"])

    def test_red_fails_on_a_regression_of_a_baseline_test(self):
        """[implement-7] A test that passed when the run started and fails now fails the red gate."""
        write(self.root / "tests" / "test_old.py", "def test():  # [members-1] old\n    pass\n")
        self.cases["[members-1] old"] = "passed"
        self.write_results()
        self.start("--area", "fees")
        self.assertEqual(self.state()["passing"], ["members-1"])
        self.inext()
        self.do_red("fees")
        self.cases["[members-1] old"] = "failed"
        self.write_results()
        code, adv = self.iadvance(1)
        self.assertIn("passed before fail now", adv["gate"]["failure"])
        self.assertIn("members-1", adv["gate"]["failure"])

    def test_red_with_a_crashing_test_command_is_not_accepted(self):
        """[implement-7] Results that cannot be read never count as red."""
        self.at_red("--area", "fees")
        self.do_red("fees")
        os.remove(str(self.root / "reports" / "junit.xml"))
        self.write_results(crash=True)
        code, adv = self.iadvance(1)
        self.assertIn("test", adv["gate"]["failure"])

    def test_red_adds_new_test_files_to_the_lock(self):
        """[implement-8] After the red gate the test files of the area are in .lock-tests, only those of this run."""
        write(self.root / ".amber" / ".lock-tests", "tests/protected_old.py\n")
        self.at_red("--area", "fees")
        self.do_red("fees")
        code, adv = self.iadvance(0)
        self.assertEqual(self.lock_lines(), ["tests/protected_old.py", "tests/test_fees.py"])
        self.assertIn(".amber/.lock-tests", adv["changed"])
        self.assertEqual(self.state()["lock"]["added"], ["tests/test_fees.py"])

    def test_empty_lock_file_is_left_alone(self):
        """[implement-8] An existing empty .lock-tests already locks all tests: nothing is added or removed."""
        write(self.root / ".amber" / ".lock-tests", "")
        self.start("--area", "fees")
        self.run_all()
        self.assertEqual(read(self.root / ".amber" / ".lock-tests"), "")

    def test_green_needs_all_tagged_tests_to_pass(self):
        """[implement-9] Every rule in scope must pass."""
        self.to_green()
        self.do_green("fees", ["fees-1", "fees-2"])
        code, adv = self.iadvance(1)
        self.assertIn("fees-F1", adv["gate"]["failure"])
        self.assertEqual(self.iimpl("next")[1]["step"]["attempt"], 2)

    def test_green_detects_changed_locked_tests(self):
        """[implement-9] A changed locked test file fails the green gate."""
        self.to_green()
        self.do_green("fees")
        write(self.root / "tests" / "test_fees.py", "weakened  # [fees-1] [fees-2] [fees-F1]\n")
        code, adv = self.iadvance(1)
        self.assertIn("tests/test_fees.py changed", adv["gate"]["failure"])

    def test_green_detects_deleted_locked_tests(self):
        """[implement-9] A deleted locked test file fails the green gate."""
        self.to_green()
        self.do_green("fees")
        os.remove(str(self.root / "tests" / "test_fees.py"))
        code, adv = self.iadvance(1)
        self.assertIn("tests/test_fees.py deleted", adv["gate"]["failure"])

    def test_regression_in_the_second_area(self):
        """[implement-9] [implement-7] Earlier green tests failing again are reported by the later gates."""
        self.start()
        for _ in range(2):
            self.play(self.inext())
            self.iadvance(0)
        doc = self.inext()
        self.assertEqual((doc["step"]["label"], doc["step"]["area"]), ("2 red", "members"))
        self.do_red("members", ["members-1"])
        self.cases[self.case_name("fees-1")] = "failed"
        self.write_results()
        code, adv = self.iadvance(1)
        self.assertIn("fees-1", adv["gate"]["failure"])
        self.cases[self.case_name("fees-1")] = "passed"
        self.write_results()
        self.iadvance(0)
        self.inext()
        self.do_green("members")
        self.cases[self.case_name("fees-2")] = "failed"
        self.write_results()
        code, adv = self.iadvance(1)
        self.assertIn("Previously passing tests fail now", adv["gate"]["failure"])

    def test_coarse_test_mode(self):
        """[implement-7] Without a JUnit report (coarse mode) the red proof means: the test command fails."""
        config = self.config()
        config["testReport"] = None
        self.save_config(config)
        self.start("--area", "fees")
        self.assertEqual(self.state()["passing"], [])
        self.inext()
        self.do_red("fees")
        self.iadvance(0)
        self.inext()
        self.do_green("fees")
        self.iadvance(0)
        doc = self.inext()
        self.assertTrue(doc["gate"]["passed"])

    def test_docs_gate_needs_green_tests(self):
        """[implement-11] The docs step passes only while the tests are still green."""
        self.start("--area", "fees")
        doc = self.inext()
        while doc["step"]["label"] != "5 docs":
            self.play(doc)
            self.iadvance(0)
            doc = self.inext()
        self.cases[self.case_name("fees-1")] = "failed"
        self.write_results()
        code, adv = self.iadvance(1)
        self.assertIn("fees-1", adv["gate"]["failure"])
        self.cases[self.case_name("fees-1")] = "passed"
        self.write_results()
        self.iadvance(0)
        self.assertEqual(self.inext()["status"], "done")

    def test_docs_gate_detects_changed_locked_tests(self):
        """[implement-11] Locked tests must still be unchanged at the docs step."""
        self.start("--area", "fees")
        doc = self.inext()
        while doc["step"]["label"] != "5 docs":
            self.play(doc)
            self.iadvance(0)
            doc = self.inext()
        write(self.root / "tests" / "test_fees.py", "x  # [fees-1] [fees-2] [fees-F1]\n")
        code, adv = self.iadvance(1)
        self.assertIn("changed", adv["gate"]["failure"])


class BlockedTests(ImplementBase):
    def fail_steps(self, attempts=3):
        for _ in range(attempts):
            self.inext()
            self.iadvance(1)

    def test_area_blocks_after_max_attempts_and_the_run_goes_on(self):
        """[implement-13] After the attempts the area is blocked, rules stay planned, an inbox item says why, and the
        next area is built."""
        self.start()
        self.play(self.inext())
        self.iadvance(0)
        self.fail_steps(3)
        state = self.state()
        self.assertEqual(state["state"], "running")
        self.assertEqual([b["ref"] for b in state["blocked"]], ["area:fees"])
        self.assertEqual({r: i["state"] for r, i in state["rules"].items()},
                         {"fees-1": "blocked", "fees-2": "blocked", "fees-F1": "blocked", "members-1": "planned"})
        self.assertEqual([s["state"] for s in state["steps"][2:4]], ["blocked", "skipped"])
        notes = sorted((self.root / ".amber" / "inbox").glob("implement-*.md"))
        self.assertEqual(len(notes), 1)
        self.assertIn("`fees`", read(notes[0]))
        self.assertIn("fees-1", read(notes[0]))
        doc = self.inext()
        self.assertEqual((doc["step"]["label"], doc["step"]["area"]), ("2 red", "members"))
        self.assert_progress_valid()
        last = self.run_all()
        self.assertEqual(last["status"], "done")
        for rule_id in ("fees-1", "fees-2", "fees-F1"):
            self.assertEqual(self.rule_status(rule_id), "planned")
        self.assertEqual(self.rule_status("members-1"), "implemented")
        self.assertEqual(last["summary"]["blocked"][0]["ref"], "area:fees")
        self.assertEqual(last["summary"]["implemented"], ["members-1"])
        progress = self.assert_progress_valid()
        self.assertEqual(progress["counts"]["areas"], {"done": 1, "total": 2, "blocked": 1})
        self.assertEqual(progress["counts"]["rules"]["blocked"], 3)
        self.assertEqual(progress["counts"]["attemptsFailed"], 3)
        self.assertIsNone(self.lock_lines())

    def test_red_can_block_an_area(self):
        """[implement-13] An area whose tests never become valid is blocked at the red step."""
        self.start()
        self.fail_steps(3)
        state = self.state()
        self.assertEqual([s["state"] for s in state["steps"][1:4]], ["blocked", "skipped", "skipped"])
        self.assertEqual(self.inext()["step"]["area"], "members")

    def test_max_attempts_comes_from_amber_json(self):
        """[implement-13] The number of attempts is rebuild.maxAttempts."""
        config = self.config()
        config["rebuild"] = {"maxAttempts": 1}
        self.save_config(config)
        self.start("--area", "fees")
        self.assertEqual(self.state()["maxAttempts"], 1)
        self.inext()
        self.iadvance(1)
        self.assertEqual(self.state()["steps"][1]["state"], "blocked")

    def test_all_areas_blocked_skips_docs(self):
        """[implement-13] [implement-11] When nothing was built the docs step is skipped; the run still ends."""
        self.start("--area", "fees")
        self.fail_steps(3)
        doc = self.inext()
        self.assertEqual(doc["status"], "done")
        self.assertEqual(self.state()["steps"][-2]["state"], "skipped")
        self.assertEqual(doc["summary"]["implemented"], [])
        self.assertEqual(self.rule_status("fees-1"), "planned")

    def test_blocked_docs_stops_the_run_and_resume_restarts_it(self):
        """[implement-13] [implement-14] A docs step that fails every attempt stops the run; resume starts it again."""
        self.start("--area", "fees")
        doc = self.inext()
        while doc["step"]["label"] != "5 docs":
            self.play(doc)
            self.iadvance(0)
            doc = self.inext()
        self.cases[self.case_name("fees-1")] = "failed"
        self.write_results()
        for _ in range(3):
            self.iadvance(1)
        self.assertEqual(self.state()["state"], "blocked")
        self.assertIn("5 docs blocked", self.state()["reason"])
        self.cases[self.case_name("fees-1")] = "passed"
        self.write_results()
        c, resumed, _ = self.iimpl("resume")
        self.assertEqual(resumed["status"], "running")
        self.inext()
        self.iadvance(0)
        self.assertEqual(self.inext()["status"], "done")

    def test_failed_promote_blocks_the_area_after_the_attempts(self):
        """[implement-13] [implement-10] A promote step that cannot promote all rules counts as a failed attempt."""
        self.start("--area", "fees")
        for _ in range(2):
            self.play(self.inext())
            self.iadvance(0)
        self.cases[self.case_name("fees-2")] = "failed"
        self.write_results()
        for _ in range(3):
            doc = self.inext()
        self.assertEqual([b["ref"] for b in self.state()["blocked"]], ["area:fees"])
        self.assertEqual(self.rule_status("fees-2"), "planned")
        self.assertEqual(doc["step"], None if doc["status"] == "done" else doc["step"])


class ControlTests(ImplementBase):
    def test_pause_resume(self):
        """[implement-14] Pause and resume change the run state and progress.json."""
        self.start()
        self.inext()
        c, doc, _ = self.iimpl("pause")
        self.assertEqual((c, doc["status"], doc["reason"]), (0, "paused", "paused by the user"))
        self.assertEqual(self.assert_progress_valid()["run"]["state"], "paused")
        c, doc, _ = self.iimpl("pause")
        self.assertEqual(c, 1)
        code, doc = self.iadvance()
        self.assertEqual(code, 1)
        self.assertEqual(self.inext()["status"], "paused")
        c, doc, _ = self.iimpl("resume")
        self.assertEqual((doc["status"], doc["step"]["label"]), ("running", "2 red"))
        self.assertEqual(self.assert_progress_valid()["run"]["state"], "running")

    def test_start_without_arguments_resumes_a_paused_run(self):
        """[implement-5] [implement-18] `start` without arguments resumes a paused run; with arguments it refuses."""
        self.start("--area", "fees")
        self.iimpl("pause")
        c, doc, _ = self.iimpl("start", "--area", "members")
        self.assertEqual(c, 1)
        self.assertEqual(doc["error"]["code"], "run-in-progress")
        doc = self.start()
        self.assertEqual((doc["command"], doc["status"]), ("start", "running"))
        self.assertEqual(self.state()["options"]["area"], "fees")
        self.assertEqual(self.start()["status"], "running")

    def test_start_without_arguments_resumes_a_blocked_run(self):
        """[implement-5] A run blocked at docs is resumed by `start` too."""
        self.start("--area", "fees")
        state = self.state()
        state["state"], state["reason"] = "blocked", "docs blocked"
        self.state_path().write_text(json.dumps(state), encoding="utf-8")
        self.assertEqual(self.start()["status"], "running")

    def test_a_finished_run_can_be_followed_by_a_new_one(self):
        """[implement-5] After done, `start` creates a new run."""
        self.start("--area", "members")
        self.assertEqual(self.run_all()["status"], "done")
        doc = self.start("--area", "fees")
        self.assertEqual(doc["status"], "running")
        self.assertEqual(self.state()["scope"], [{"ref": "area:fees"}])

    def test_abort_removes_lock_entries_and_keeps_the_rules(self):
        """[implement-14] Abort ends the run, removes this run's lock entries and leaves every rule as it is."""
        write(self.root / ".amber" / ".lock-tests", "tests/protected_old.py\n")
        self.start()
        for _ in range(2):
            self.play(self.inext())
            self.iadvance(0)
        doc = self.inext()  # promote of fees, then red of members
        self.assertEqual(doc["step"]["label"], "2 red")
        self.assertEqual(self.rule_status("fees-1"), "implemented")
        self.assertEqual(self.lock_lines(), ["tests/protected_old.py", "tests/test_fees.py"])
        c, doc, _ = self.iimpl("abort")
        self.assertEqual((c, doc["status"]), (0, "aborted"))
        self.assertEqual(self.lock_lines(), ["tests/protected_old.py"])
        self.assertEqual(self.rule_status("fees-1"), "implemented")
        self.assertEqual(self.rule_status("members-1"), "planned")
        progress = self.assert_progress_valid()
        self.assertEqual(progress["run"]["state"], "aborted")
        self.assertIsNotNone(progress["run"]["endedAt"])
        c, doc, _ = self.iimpl("abort")
        self.assertEqual(c, 1)
        c, doc, _ = self.iimpl("next")
        self.assertEqual(doc["status"], "aborted")

    def test_abort_deletes_a_lock_file_the_run_created(self):
        """[implement-14] A .lock-tests the run created disappears again when no line is left."""
        self.start("--area", "fees")
        self.play(self.inext())
        self.iadvance(0)
        self.assertEqual(self.lock_lines(), ["tests/test_fees.py"])
        self.iimpl("abort")
        self.assertIsNone(self.lock_lines())
        self.assertFalse((self.root / ".amber" / ".lock-tests").exists())

    def test_abort_while_paused(self):
        """[implement-14] A paused run can be aborted."""
        self.start()
        self.iimpl("pause")
        c, doc, _ = self.iimpl("abort")
        self.assertEqual(doc["status"], "aborted")

    def test_resume_without_a_run_changes_nothing(self):
        """[implement-14] `resume` without a run says so and creates nothing."""
        c, doc, _ = self.iimpl("resume")
        self.assertEqual((c, doc["status"]), (0, None))
        self.assertFalse(self.state_path().exists())

    def test_next_and_advance_without_a_run(self):
        """[implement-6] next, advance, pause and abort without a run fail with a clear message."""
        for command in ("next", "advance", "pause", "abort"):
            c, doc, _ = self.iimpl(command)
            self.assertEqual((c, doc["error"]["code"]), (2, "no-run"), command)

    def test_resume_after_interruption_in_a_new_process(self):
        """[implement-18] A new process continues from the state file at the step that was interrupted."""
        self.start()
        self.play(self.inext())
        self.iadvance(0)
        self.inext()
        env = dict(os.environ, PYTHONPATH=str(ROOT / "scripts"))
        out = subprocess.run([sys.executable, "-m", "sdd_amber", "implement", "next", "--json"], cwd=str(self.root),
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        doc = json.loads(out.stdout.decode("utf-8"))
        self.assertEqual((doc["step"]["label"], doc["step"]["area"], doc["step"]["state"]),
                         ("3 green", "fees", "running"))
        out = subprocess.run([sys.executable, "-m", "sdd_amber", "implement", "start", "--json"], cwd=str(self.root),
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        self.assertEqual(json.loads(out.stdout.decode("utf-8"))["step"]["label"], "3 green")

    def test_locks_survive_a_new_process(self):
        """[implement-8] [implement-14] The lock bookkeeping is in the state file, so another process can abort."""
        self.start("--area", "fees")
        self.play(self.inext())
        self.iadvance(0)
        env = dict(os.environ, PYTHONPATH=str(ROOT / "scripts"))
        subprocess.run([sys.executable, "-m", "sdd_amber", "implement", "abort", "--json"], cwd=str(self.root),
                       env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        self.assertIsNone(self.lock_lines())


class ReviewLoopTests(ImplementBase):
    def setUp(self):
        super().setUp()
        config = self.config()
        config["implement"] = {"reviewRounds": 2}
        self.save_config(config)

    def finding(self, fid, problem, severity="high", rule="fees-1"):
        return {"id": fid, "severity": severity, "rule": rule, "file": "src/fees/fees.py", "line": 1,
                "problem": problem, "fix": "change it"}

    def labels(self):
        return [s["label"] for s in self.state()["steps"]]

    def test_clean_review_ends_the_loop(self):
        """[implement-24] One review round without findings; the run is done and progress shows the loop."""
        self.start()
        last = self.run_all()
        self.assertEqual(last["status"], "done")
        self.assertIn("6 review 1", self.labels())
        self.assertNotIn("7 fix 1", self.labels())
        self.assertEqual(last["summary"]["review"]["round"], 1)
        progress = self.assert_progress_valid()
        self.assertEqual(progress["counts"]["review"], {"round": 1, "maxRounds": 2, "open": 0, "fixed": 0,
                                                       "unresolved": 0})
        self.assertEqual(list((self.root / ".amber" / "inbox").glob("review-*.md")), [])

    def test_findings_are_fixed_once_and_repeats_become_a_shortcut_decision(self):
        """[implement-24] [implement-25] A finding goes to one fix; when it comes back it is not sent again and ends
        in a shortcut decision; low findings are only recorded."""
        self.findings_by_round = {1: [self.finding("F1", "Rounding is wrong for families."),
                                      self.finding("F2", "Name could be clearer.", severity="low")],
                                  2: [self.finding("F1", "Rounding is wrong for families.")]}
        self.start()
        last = self.run_all()
        self.assertEqual(last["status"], "done")
        self.assertEqual(self.labels()[-4:], ["6 review 1", "7 fix 1", "6 review 2", "done"])
        review = last["summary"]["review"]
        self.assertEqual((review["fixed"], review["unresolved"], review["low"]), (1, 1, 1))
        decision = list((self.root / ".amber" / "behavior" / "fees" / "decisions").glob(review["decision"] + "-*.md"))
        text = read(decision[0])
        self.assertIn("Status: shortcut", text)
        self.assertIn("Rounding is wrong for families.", text)
        self.assertEqual(list((self.root / ".amber" / "inbox").glob("review-*.md")), [])

    def test_last_round_findings_are_not_fixed(self):
        """[implement-25] New findings of the last round stay unresolved instead of starting another round."""
        self.findings_by_round = {1: [self.finding("F1", "First problem.")],
                                  2: [self.finding("F2", "Second problem.")]}
        self.start()
        last = self.run_all()
        self.assertEqual(self.labels().count("7 fix 1"), 1)
        self.assertNotIn("7 fix 2", self.labels())
        self.assertEqual(last["summary"]["review"]["unresolved"], 1)

    def test_invalid_findings_file_retries_then_skips_the_review(self):
        """[implement-24] An invalid findings file fails the gate; after the last attempt the loop ends, the run
        is not blocked."""
        self.start()
        for _ in range(60):
            doc = self.inext()
            if doc["status"] != "running" or doc["step"]["id"] == "review":
                break
            self.play(doc)
            self.iadvance()
        self.assertEqual(doc["step"]["id"], "review")
        for _ in range(6):
            write(self.root / doc["inputs"]["findingsFile"], "not json")
            self.iadvance()
            current = [s for s in self.state()["steps"] if s["label"] == "6 review 1"][0]
            if current["state"] not in ("failed", "running", "pending"):
                break
        self.assertEqual((current["state"], current["failures"]), ("skipped", 3))
        last = self.inext()
        self.assertEqual(last["status"], "done")
        self.assertEqual(last["summary"]["blocked"], [])


class ToolsStepTests(ImplementBase):
    def pending(self, check_exit):
        config = self.config()
        config["installedPresets"] = {"lint-x": {"version": "1.0.0", "languages": ["python"],
                                                 "setupPending": [{"description": "nothing",
                                                                   "command": [sys.executable, "-c", "pass"]}],
                                                 "deferred": {"lintOnEdit": True}}}
        config["lintCheckCommand"] = [sys.executable, "-c", "import sys; sys.exit(%d)" % check_exit]
        self.save_config(config)

    def test_tools_step_runs_the_lint_check_and_switches_lint_on_edit_on(self):
        """[implement-27] Pending preset setup adds a tools step; its gate runs the lint check; on success the
        deferred settings are applied and nothing is pending any more."""
        self.pending(0)
        self.start()
        self.assertIn("tools", [s["id"] for s in self.state()["steps"]])
        last = self.run_all()
        self.assertEqual(last["status"], "done")
        config = self.config()
        self.assertTrue(config["lintOnEdit"])
        self.assertNotIn("setupPending", config["installedPresets"]["lint-x"])

    def test_failing_tools_step_never_blocks_the_run(self):
        """[implement-27] A lint check that keeps failing skips the tools step; the run ends, the summary says why."""
        self.pending(1)
        self.start()
        for _ in range(60):
            last = self.inext()
            if last["status"] != "running":
                break
            self.play(last)
            self.iadvance()
        self.assertEqual(last["status"], "done")
        self.assertIn("lint check", last["summary"]["toolsProblem"])
        self.assertFalse(self.config()["lintOnEdit"])
        self.assertEqual([s["state"] for s in self.state()["steps"] if s["id"] == "tools"], ["skipped"])


class ReviewRulesTests(ImplementBase):
    def setUp(self):
        super().setUp()
        tech = self.root / ".amber" / "layers" / "tech" / "spec.md"
        write(tech, read(tech).replace("|---|---|---|---|---|---|\n",
                                       "|---|---|---|---|---|---|\n| tech-1 | The code uses one language. | planned "
                                       "| \u2014 | review | \u2014 |\n", 1))
        config = self.config()
        config["implement"] = {"reviewRounds": 2}
        self.save_config(config)
        self.reindex()

    def status_of(self, rule_id):
        from sdd_amber.blueprint.model import Blueprint
        return Blueprint(self.root).entry_map()[rule_id].status

    def test_checked_review_rules_are_promoted(self):
        """[implement-32] Planned review rules of areas and layers go to the reviewer and are promoted at the end
        when no finding names them."""
        self.start()
        doc = self.inext()
        while doc["status"] == "running" and doc["step"]["id"] != "review":
            self.play(doc)
            self.iadvance()
            doc = self.inext()
        self.assertEqual(sorted(r["id"] for r in doc["inputs"]["checkRules"]), ["members-2", "tech-1"])
        last = self.run_all()
        self.assertEqual(sorted(last["summary"]["reviewed"]), ["members-2", "tech-1"])
        self.assertEqual((self.status_of("members-2"), self.status_of("tech-1")), ("implemented", "implemented"))

    def test_a_review_rule_with_an_open_finding_stays_planned(self):
        """[implement-32] A review rule named by a finding that stays open is not promoted."""
        finding = {"id": "F1", "severity": "high", "rule": "tech-1", "file": None, "line": None,
                   "problem": "Two languages are used.", "fix": "use one"}
        self.findings_by_round = {1: [finding], 2: [finding]}
        self.start()
        last = self.run_all()
        self.assertEqual(last["summary"]["reviewed"], ["members-2"])
        self.assertEqual([k["rule"] for k in last["summary"]["reviewOpen"]], ["tech-1"])
        self.assertEqual(self.status_of("tech-1"), "planned")


class AssumptionTests(ImplementBase):
    def file_name(self):
        return ".amber/inbox/implement-assumption-%s.md" % clock.today()

    def test_assumption_files_are_counted(self):
        """[implement-12] An assumptions file written during the run is counted in state, progress and status."""
        self.start("--area", "fees")
        self.assertEqual(self.assert_progress_valid()["counts"]["assumptions"], 0)
        doc = self.inext()
        self.assertEqual(doc["inputs"]["assumptionsFile"], self.file_name())
        self.play(doc)
        self.write_assumption()
        self.iadvance(0)
        self.assertEqual(self.state()["assumptions"], [self.file_name()])
        self.assertEqual(self.assert_progress_valid()["counts"]["assumptions"], 1)
        c, status, _ = self.cli_json(self.root, "status")
        self.assertEqual(status["details"]["assumptions"], 1)
        last = self.run_all()
        self.assertEqual(last["summary"]["assumptions"], [self.file_name()])

    def test_assumptions_become_a_decision_and_leave_the_inbox(self):
        """[resolve-68][implement-22] At the end of a run the assumption note becomes an Origin: ai decision and is archived."""
        self.start("--area", "fees")
        doc = self.inext()
        self.play(doc)
        self.write_assumption("## fees-1: rounding\n- Open point: no rounding is named.\n- Reading: cents.\n")
        self.iadvance(0)
        last = self.run_all()
        self.assertFalse((self.root / self.file_name()).exists())
        folded = last["summary"]["assumptionDecisions"]
        self.assertEqual(len(folded), 1)
        found = list((self.root / ".amber" / "behavior" / "fees" / "decisions").glob(folded[0] + "-*.md"))
        self.assertEqual(len(found), 1)
        text = read(found[0])
        self.assertIn("Origin: ai", text)
        self.assertIn("Reading: cents.", text)
        self.assertEqual(list((self.root / ".amber" / "inbox").glob("implement-assumption-*.md")), [])

    def test_folded_note_headings_stay_below_the_decision_section(self):
        """[implement-22] The note's title is dropped and its headings move two levels down inside Decision; the
        inbox status no longer lists the archived note."""
        self.start("--area", "fees")
        doc = self.inext()
        self.play(doc)
        run_cli(["inbox", "status", "--write"], self.root)
        self.write_assumption("# Assumptions\n\n## fees-1: rounding\n- Reading: cents.\n\n# Docs\n\n## fees-2: x\n- y\n")
        self.iadvance(0)
        last = self.run_all()
        found = list((self.root / ".amber" / "behavior" / "fees" / "decisions").glob(
            last["summary"]["assumptionDecisions"][0] + "-*.md"))
        text = read(found[0])
        self.assertIn("#### fees-1: rounding", text)
        self.assertIn("### Docs", text)
        self.assertNotIn("\n# ", text.split("## Decision", 1)[1])
        status = json.loads(read(self.root / ".amber" / "inbox" / "status.json"))
        self.assertEqual([i["path"] for i in status["items"] if "implement-assumption" in i["path"]], [])

    def test_an_older_assumption_file_is_not_counted(self):
        """[implement-12] A file that existed unchanged when the run started is not this run's assumption."""
        self.write_assumption("Old.")
        self.start("--area", "fees")
        self.run_all()
        self.assertEqual(self.state()["assumptions"], [])

    def test_a_file_extended_by_the_run_counts(self):
        """[implement-12] The run appending to today's existing file counts that file."""
        path = self.write_assumption("Old.")
        self.start("--area", "fees")
        self.inext()
        write(path, read(path) + "\nNew assumption.\n")
        self.iadvance()
        self.assertEqual(len(self.state()["assumptions"]), 1)


class OutputTests(ImplementBase):
    def test_every_document_matches_the_run_step_schema(self):
        """[implement-16] start, next, advance, pause, resume and abort answer with valid run-step documents."""
        docs = [self.start("--area", "fees"), self.inext()]
        self.play(docs[-1])
        docs.append(self.iadvance(0)[1])
        docs.append(self.iimpl("pause")[1])
        docs.append(self.iimpl("resume")[1])
        docs.append(self.iimpl("abort")[1])
        for doc in docs:
            self.assertEqual(validator.validate_named(doc, "run-step"), [], doc["command"])
        self.assertEqual([d["command"] for d in docs], ["start", "next", "advance", "pause", "resume", "abort"])

    def test_text_output(self):
        """[implement-17] The text forms name the run state; the final text lists implemented rules."""
        self.start("--area", "members")
        c, out, _ = run_cli(["implement", "next"], self.root)
        self.assertIn("implement running", out)
        self.assertIn("agent sdd-amber:amber-test-writer", out)
        self.assertIn("then: sdd-amber implement advance", out)
        self.do_red("members")
        self.iadvance(0)
        self.run_all()
        c, out, _ = run_cli(["implement", "next"], self.root)
        self.assertIn("implemented: members-1", out)

    def test_status_json_lists_the_run(self):
        """[implement-16] status.json lists the implement run."""
        self.start("--area", "fees")
        c, status, _ = self.cli_json(self.root, "status")
        run = [r for r in status["runs"] if r["kind"] == "implement"][0]
        self.assertEqual((run["state"], run["step"]), ("running", "2 red"))


if __name__ == "__main__":
    unittest.main()
