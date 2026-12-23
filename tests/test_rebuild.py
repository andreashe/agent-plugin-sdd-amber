"""The rebuild state machine: steps, gates, attempts, blocked, pause/resume, resume after interruption (5.10)."""
import json
import os
import shutil
import subprocess
import sys
import unittest

from helpers import ROOT, read, rule, spec_text, write
from rebuild_fixture import AREA_TESTS, RebuildBase, config_json
from test_arch import CRITERIA, first_name, variant_a, variant_b

from sdd_amber.blueprint import config as cfg
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.checks import fingerprint
from sdd_amber.machine import validator
from sdd_amber.platform import trust
from sdd_amber.rebuild import steps as steps_mod
from sdd_amber.runs import clock

ORDER = ["0 setup", "1 variants", "1 judge-1", "1 judge-2", "1 judge-3", "1 architecture", "1 pause", "1 skeleton",
         "2 red", "3 green", "2 red", "3 green", "4 refactor", "5 verify", "6 review", "7 docs", "done"]


class StepOrderTests(unittest.TestCase):
    def test_step_order_for_every_option_combination(self):
        """[rebuild-56] [rebuild-16] [rebuild-62] The order is fixed; unused optional steps are skipped from the
        start; red and green alternate per area."""
        for comparison in (True, False):
            for pause in (True, False):
                for review in (True, False):
                    config = config_json("t", pause=pause, review=review)
                    built = steps_mod.build(config, comparison)
                    self.assertEqual([s["label"] for s in built], ORDER)
                    self.assertEqual([s["area"]["ref"] if s["area"] else None for s in built][8:12],
                                     ["area:fees", "area:fees", "area:members", "area:members"])
                    skipped = {s["label"] for s in built if s["state"] == "skipped"}
                    expected = set()
                    if not comparison:
                        expected |= {"1 variants", "1 judge-1", "1 judge-2", "1 judge-3"}
                    if not pause:
                        expected.add("1 pause")
                    if not review:
                        expected.add("6 review")
                    self.assertEqual(skipped, expected, (comparison, pause, review))

    def test_agents_models_and_instruction_files(self):
        """[rebuild-2] Every agent step names a full plugin agent name, a model key and an instruction file."""
        for step_id, (label, phase, agent, model_key, instruction) in steps_mod.DEFINITIONS.items():
            self.assertTrue(instruction.endswith(".md"))
            if agent:
                self.assertTrue(agent.startswith("sdd-amber:amber-"), step_id)
                self.assertIn(model_key, ("architect", "judge", "tests", "implement", "verify", "review"))
            else:
                self.assertIn(step_id, ("setup", "pause", "done"))
        self.assertTrue(steps_mod.instruction_path("red.md").endswith("skills/rebuild/phases/red.md"))


class FlowTests(RebuildBase):
    def test_first_next_creates_state_and_checklist(self):
        """[rebuild-4] [rebuild-13] [rebuild-1] [api-48] The first `next` creates the state from rebuild.md and
        generates rebuild-progress.md with every rule, fixed requirement and kept-layer rule."""
        self.make_target()
        doc = self.next()
        self.assertEqual(validator.validate_named(doc, "run-step"), [])
        self.assertEqual((doc["status"], doc["step"]["label"], doc["agent"], doc["step"]["attempt"]),
                         ("running", "0 setup", None, 1))
        self.assertEqual(doc["inputs"]["canary"], ".amber/.guard-canary")
        state = self.state()
        self.assertEqual(validator.validate_named(state, "rebuild-state"), [])
        for key in ("schema", "schemaVersion", "kind", "state", "reason", "step", "area", "attempt", "startedAt",
                    "updatedAt", "scope", "progress", "blocked", "assumptions"):
            self.assertIn(key, state)
        self.assertEqual(state["originalStatus"]["fees-1"]["status"], "implemented")
        checklist = read(self.target / ".amber" / "rebuild-progress.md")
        for line in ("- [ ] `fees-1` \u2014 test", "- [ ] `fees-F1` \u2014 test", "- [ ] `members-2` \u2014 review",
                     "## Layer `tech`", "- [ ] `tech-1` \u2014 review"):
            self.assertIn(line, checklist)
        self.assertEqual(state["progress"]["total"], 6)
        self.assertEqual(self.labels()[0], ("0 setup", None, "running"))

    def test_happy_path_to_done(self):
        """[rebuild-56] [rebuild-26] [rebuild-38] [rebuild-39] [rebuild-F2] A full run ends with the audit event, the
        original statuses restored, the test lock removed and the record files kept; clean archives them."""
        self.make_target(review=True)
        doc = self.run_until()
        self.assertEqual((doc["status"], doc["result"]), ("done", "passed"))
        self.assertEqual([label for label, _, state in self.labels() if state == "done"],
                         ["0 setup", "1 architecture", "1 skeleton", "2 red", "3 green", "2 red", "3 green",
                          "4 refactor", "5 verify", "6 review", "7 docs", "done"])
        entries = Blueprint(self.target).entry_map()
        self.assertEqual((entries["fees-1"].status, entries["fees-1"].since), ("implemented", "1.0.0"))
        self.assertEqual((entries["fees-2"].status, entries["fees-2"].since), ("shortcut", "1.1.0"))
        self.assertEqual(entries["members-2"].status, "implemented")
        event = list((self.target / ".amber" / "audit").glob("E*-rebuild-*.md"))
        self.assertEqual(len(event), 1)
        text = read(event[0])
        self.assertIn("- Kind: rebuild", text)
        self.assertIn("Result: passed", text)
        self.assertIn("rebuild-report-", text)
        self.assertIn("- layers/tech: keep", text)
        self.assertIn("- implement: inherit", text)
        self.assertFalse((self.target / ".amber" / ".lock-tests").exists())
        for name in ("rebuild-state.json", "rebuild-progress.md", "rebuild-verdicts.json"):
            self.assertTrue((self.target / ".amber" / name).is_file(), name)
        report = list((self.target / ".amber" / "inbox").glob("rebuild-report-*.md"))[0]
        self.assertEqual(read(report).split("\n")[0], "Result: passed")
        self.assertTrue(read(self.target / ".amber" / "rebuild-progress.md").count("- [x]") >= 6)
        code, doc, _ = self.cli_json(self.target, "validate")
        self.assertEqual(doc["errors"], [])
        code, doc, _ = self.rb("clean")
        self.assertEqual(code, 0, doc)
        self.assertFalse((self.target / ".amber" / "rebuild-state.json").exists())
        archived = self.target / ".amber" / "inbox" / "archive" / clock.today()
        self.assertTrue((archived / "rebuild-progress.md").is_file())

    def test_next_output_names_agent_model_and_instruction(self):
        """[rebuild-2] [rebuild-12] `next` prints the full agent name, the model alias (inherit -> null) and the
        instruction file; no question is asked."""
        self.make_target()
        doc = self.run_until("2 red")
        self.assertEqual((doc["agent"], doc["model"], doc["modelAlias"]), ("sdd-amber:amber-test-writer", "sonnet",
                                                                           "sonnet"))
        self.assertTrue(doc["instruction"].endswith("skills/rebuild/phases/red.md"))
        self.assertEqual(doc["inputs"]["rules"], AREA_TESTS["fees"])
        self.assertEqual(doc["then"], "sdd-amber rebuild advance")
        self.play(doc)
        self.advance(0)
        doc = self.next()
        self.assertEqual((doc["step"]["label"], doc["agent"], doc["model"], doc["modelAlias"]),
                         ("3 green", "sdd-amber:amber-implementer", None, "inherit"))

    # -- setup -----------------------------------------------------------------------------------------------------
    def test_canary_stops_the_run(self):
        """[rebuild-14] [rebuild-10] An existing canary is deleted and the run stops blocked with an explanation;
        restarting resumes at setup with the counter reset."""
        self.make_target()
        self.next()
        write(self.target / ".amber" / ".guard-canary", "x")
        code, doc = self.advance(1)
        self.assertFalse((self.target / ".amber" / ".guard-canary").exists())
        self.assertEqual(doc["status"], "blocked")
        self.assertIn("hooks are not active", doc["gate"]["failure"])
        self.assertEqual(self.state()["blocked"][0]["ref"], "step:0 setup")
        self.assertEqual(self.next()["status"], "blocked")
        code, doc, _ = self.rb("resume")
        self.assertEqual((doc["status"], doc["step"]["label"], doc["step"]["attempt"]), ("running", "0 setup", 1))
        self.assertEqual(self.state()["blocked"], [])
        self.advance(0)

    def test_setup_gate_attempts_and_blocked(self):
        """[rebuild-15] [rebuild-7] [rebuild-8] [rebuild-9] [rebuild-10] Validation errors fail the setup gate; the
        failure is handed on; after three failures the step blocks and the run stops; resume resets the counter."""
        self.make_target()
        self.next()
        spec = self.target / ".amber" / "behavior" / "fees" / "spec.md"
        good = read(spec)
        write(spec, good.replace("| D00001 |", "| D09999 |"))
        code, doc = self.advance(1)
        self.assertIn("validation", doc["gate"]["failure"])
        doc = self.next()
        self.assertEqual(doc["step"]["attempt"], 2)
        self.assertIn("validation", doc["lastFailure"])
        self.advance(1)
        code, doc = self.advance(1)
        self.assertEqual(doc["status"], "blocked")
        self.assertIn("3 failed attempts", doc["reason"] + json.dumps(self.state()["blocked"]))
        self.assertEqual(self.progress()["steps"][0]["state"], "blocked")
        write(spec, good)
        self.rb("resume")
        self.assertEqual(self.next()["step"]["attempt"], 1)
        self.advance(0)

    def test_setup_requires_complete_rebuild_md(self):
        """[rebuild-15] An incomplete rebuild.md fails the setup gate."""
        self.make_target()
        self.next()
        path = self.target / ".amber" / "rebuild.md"
        write(path, read(path).replace("review:    opus\n", ""))
        code, doc = self.advance(1)
        self.assertIn("key 'review' is missing", doc["gate"]["failure"])

    # -- architecture, pause, skeleton -----------------------------------------------------------------------------
    def test_architecture_gate(self):
        """[rebuild-17] [rebuild-18] [rebuild-29] Missing settings fail the gate; passing records command trust."""
        self.make_target()
        self.run_until("1 architecture")
        self.next()
        code, doc = self.advance(1)
        failure = doc["gate"]["failure"]
        for text in ("areaPaths has no paths for area fees", "testCommand is not set", "JUnit report",
                     "protectedPaths is empty"):
            self.assertIn(text, failure)
        self.do_architecture()
        config = self.tconfig()
        config["testReport"] = None
        from sdd_amber.blueprint import config as cfg
        cfg.write_config(self.target, config)
        code, doc = self.advance(1)
        self.assertIn("JUnit report", doc["gate"]["failure"])
        self.do_architecture()
        self.assertFalse(trust.is_trusted(self.target, self.tconfig()))
        self.advance(0)
        self.assertTrue(trust.is_trusted(self.target, self.tconfig()))

    def test_tech_rule_required(self):
        """[rebuild-18] The technology layer needs a rule that is not removed."""
        self.make_target()
        self.set_spec_target("tech", [rule("tech-1", "Old.", status="removed", decision="D00001")])
        self.run_until("1 architecture")
        self.next()
        self.do_architecture()
        code, doc = self.advance(1)
        self.assertIn("layers/tech/spec.md has no rule that is not removed", doc["gate"]["failure"])

    def set_spec_target(self, name, rules):
        write(self.target / ".amber" / "layers" / name / "spec.md", spec_text(name, rules=rules, kind="layer"))

    def test_pause_after_architecture(self):
        """[rebuild-52] [rebuild-11] The run pauses after the architecture, says that no software exists yet and shows
        a summary; resume continues with the skeleton."""
        self.make_target(pause=True)
        doc = self.run_until("1 skeleton")
        self.assertEqual(doc["status"], "paused")
        self.assertEqual(doc["step"]["label"], "1 pause")
        self.assertTrue(doc["reason"].startswith("the software is not built yet"), doc["reason"])
        self.assertIn("/sdd-amber:rebuild again", doc["reason"])
        text = read(ROOT / "skills" / "rebuild" / "SKILL.md")
        self.assertIn("The software is not built yet", text)
        self.assertEqual(doc["summary"]["technology"][0]["id"], "tech-1")
        self.assertIn("testCommand", doc["summary"]["commands"])
        self.assertEqual(doc["summary"]["areaPaths"]["fees"], ["src/fees/**"])
        code, adv, _ = self.rb("advance")
        self.assertEqual(code, 1)
        self.clock.advance(3600)
        code, doc, _ = self.rb("resume")
        self.assertEqual((doc["status"], doc["step"]["label"]), ("running", "1 skeleton"))
        pause_step = [s for s in self.state()["steps"] if s["id"] == "pause"][0]
        self.assertEqual((pause_step["state"], pause_step["durationSeconds"]), ("done", 0))

    def test_skeleton_gate(self):
        """[rebuild-20] The skeleton gate needs a parseable JUnit report (exit code ignored) and then stores the
        protected hashes."""
        self.make_target()
        self.run_until("1 skeleton")
        self.next()
        code, doc = self.advance(1)
        self.assertIn("JUnit report", doc["gate"]["failure"])
        self.do_skeleton()
        self.write_results(crash=True)
        code, doc = self.advance(1)
        self.assertIn("reports/junit.xml", doc["gate"]["failure"])
        self.results(**{"[x-1] failing": "failed"})
        self.advance(0)
        store = json.loads(read(fingerprint.store_path(self.target)))
        self.assertIn("runner.py", store["protected"]["files"])
        self.assertIn("runner.py", self.state()["fingerprints"]["protected"]["files"])

    # -- red -------------------------------------------------------------------------------------------------------
    def test_red_needs_tags(self):
        """[rebuild-21] Every test rule and fixed requirement of the area needs a tagged test."""
        self.make_target()
        self.run_until("2 red")
        self.next()
        self.do_red("fees", rules=["fees-1"])
        code, doc = self.advance(1)
        self.assertIn("without a tagged test: fees-2, fees-F1", doc["gate"]["failure"])

    def test_red_proof(self):
        """[rebuild-22] [rebuild-24] A passing tagged test fails the red proof; failing and erroring tests are red;
        on passing the test files are fingerprinted and locked."""
        self.make_target()
        self.run_until("2 red")
        self.next()
        self.do_red("fees")
        self.results(**{"[fees-1] behaves": "passed", "[fees-2] behaves": "error"})
        code, doc = self.advance(1)
        self.assertIn("pass without code", doc["gate"]["failure"])
        self.assertIn("[fees-1] behaves", doc["gate"]["failure"])
        self.results(**{"[fees-1] behaves": "skipped"})
        code, doc = self.advance(0)
        self.assertEqual(read(self.target / ".amber" / ".lock-tests"), "tests/test_fees.py\n")
        store = json.loads(read(fingerprint.store_path(self.target)))
        self.assertIn("tests/test_fees.py", store["areas"]["fees"]["files"])
        self.assertEqual(self.state()["rules"]["fees-1"]["state"], "red")
        self.assertEqual(self.progress()["rules"][0], {"ref": "rule:fees-1", "area": "area:fees", "state": "red"})

    def test_area_without_rules_does_not_stop_the_run(self):
        """[rebuild-55] An area without any content is skipped, also as the first area."""
        self.make_source()
        self.transfer()
        self.import_(answers={"buildOrder": ["data", "fees", "members"], "reviewAtEnd": False})
        doc = self.run_until()
        self.assertEqual((doc["status"], doc["result"]), ("done", "passed"))
        self.assertEqual([state for _, area, state in self.labels() if area == "data"], ["skipped", "skipped"])
        self.assertEqual([state for _, area, state in self.labels() if area == "fees"], ["done", "done"])

    def test_first_area_without_tests_does_not_lock_all_tests(self):
        """[rebuild-24] An area whose rules are only reviewed locks nothing, so the next area can write its tests."""
        self.make_source(fees_rules=[rule("fees-1", "Fees are fair.", status="implemented", since="1.0.0",
                                          verify="review")], fees_fixed=[])
        self.make_target(source=False)
        self.run_until("2 red")
        self.next()
        self.write_results()
        self.advance(0)
        self.assertEqual(self.state()["step"], "3 green")
        self.assertFalse((self.target / ".amber" / ".lock-tests").exists())
        self.advance(0)
        self.assertEqual((self.next()["step"]["label"], self.next()["step"]["area"]), ("2 red", "members"))

    def test_red_with_build_failure_is_red(self):
        """[rebuild-22] A run that fails before producing results counts as red."""
        self.make_target()
        self.run_until("2 red")
        self.next()
        self.do_red("fees")
        (self.target / "reports" / "junit.xml").unlink()
        self.write_results(crash=True)
        self.advance(0)

    def test_red_regression_of_earlier_area(self):
        """[rebuild-23] A tagged test of an earlier area that passed before must not fail now."""
        self.make_target()
        self.run_until("2 red")
        doc = self.next()
        self.assertEqual(doc["step"]["area"], "fees")
        self.run_until_area_red("members")
        self.next()
        self.do_red("members")
        self.results(**{"[fees-2] behaves": "failed"})
        code, doc = self.advance(1)
        self.assertIn("earlier areas that passed before fail now: rule:fees-2", doc["gate"]["failure"])

    def run_until_area_red(self, area):
        for _ in range(20):
            doc = self.next()
            if doc["step"]["label"] == "2 red" and doc["step"]["area"] == area:
                return doc
            self.play(doc)
            self.advance(0)
        self.fail("no red step for %s" % area)

    # -- green -----------------------------------------------------------------------------------------------------
    def test_green_gate_checks(self):
        """[rebuild-25] [rebuild-27] Failing tests, a changed locked test file and a changed protected file fail the
        green gate."""
        self.make_target()
        self.run_until("3 green")
        self.next()
        code, doc = self.advance(1)
        self.assertIn("3 tagged rule(s) of fees still fail", doc["gate"]["failure"])
        self.do_green("fees")
        test_file = self.target / "tests" / "test_fees.py"
        original = read(test_file)
        write(test_file, original + "# weakened\n")
        code, doc = self.advance(1)
        self.assertIn("tests/test_fees.py changed", doc["gate"]["failure"])
        write(test_file, original)
        write(self.target / "runner.py", read(self.target / "runner.py") + "\n# changed\n")
        code, doc = self.advance(1)
        self.assertEqual(doc["status"], "running")
        self.assertIn("runner.py protected file changed", self.state()["steps"][9]["lastFailure"] or "")

    def test_green_ticks_and_restores(self):
        """[rebuild-26] The CLI ticks a rule only when all its tagged tests pass and restores its original status."""
        self.make_target()
        self.run_until("3 green")
        self.next()
        self.do_green("fees")
        self.advance(0)
        checklist = read(self.target / ".amber" / "rebuild-progress.md")
        self.assertIn("- [x] `fees-1` \u2014 test", checklist)
        self.assertIn("- [ ] `members-1` \u2014 test", checklist)
        entries = Blueprint(self.target).entry_map()
        self.assertEqual((entries["fees-1"].status, entries["fees-1"].since), ("implemented", "1.0.0"))
        self.assertEqual(entries["members-1"].status, "planned")
        self.assertEqual(self.progress()["counts"]["rules"]["done"], 3)

    def test_blocked_green_continues(self):
        """[rebuild-9] A blocked code-green step leaves the area unticked and the run continues with the next area."""
        self.make_target()
        self.run_until("3 green")
        for attempt in range(3):
            self.next()
            code, doc = self.advance(1)
        self.assertEqual(doc["status"], "running")
        doc = self.next()
        self.assertEqual((doc["step"]["label"], doc["step"]["area"]), ("2 red", "members"))
        state = self.state()
        self.assertEqual(state["rules"]["fees-1"]["state"], "blocked")
        self.assertEqual(state["blocked"][0]["ref"], "area:fees")
        progress = self.progress()
        self.assertEqual(progress["counts"]["areas"]["blocked"], 1)
        self.assertEqual(progress["counts"]["rules"]["blocked"], 3)
        self.assertEqual(progress["counts"]["attemptsFailed"], 3)
        green = [p for p in progress["phases"] if p["id"] == "green"][0]
        self.assertEqual(green["areas"][0]["state"], "blocked")
        self.assertIn("- [ ] `fees-1`", read(self.target / ".amber" / "rebuild-progress.md"))

    # -- refactor, verify, review, docs ----------------------------------------------------------------------------
    def test_refactor_gate(self):
        """[rebuild-28] Ticked tests must still pass and the project-wide lint command must succeed."""
        self.make_target()
        self.run_until("4 refactor")
        self.next()
        self.results(**{"[fees-1] behaves": "failed"})
        code, doc = self.advance(1)
        self.assertIn("Ticked rules fail now: rule:fees-1", doc["gate"]["failure"])
        self.results(**{"[fees-1] behaves": "passed"})
        config = self.tconfig()
        config["lintCheckCommand"] = [sys.executable, "-c", "import sys; print('lint says no'); sys.exit(1)"]
        from sdd_amber.blueprint import config as cfg
        cfg.write_config(self.target, config)
        code, doc = self.advance(1)
        self.assertIn("not trusted", doc["gate"]["failure"])
        trust.store_trust(self.target, self.tconfig())
        code, doc = self.advance(1)
        self.assertEqual(doc["status"], "blocked")
        self.assertIn("lint says no", self.state()["steps"][12]["lastFailure"])

    def test_verify_incomplete_verdicts_retry_without_repair(self):
        """[rebuild-30] Missing verdicts fail the gate without a repair step."""
        self.make_target()
        self.run_until("5 verify")
        self.next()
        code, doc = self.advance(1)
        self.assertIn("rebuild-verdicts.json is missing", doc["gate"]["failure"])
        self.write_verdicts(skip=("tech-1",))
        code, doc = self.advance(1)
        self.assertIn("no verdict for: tech-1", doc["gate"]["failure"])
        self.assertEqual(doc["step"]["label"], "5 verify")
        self.assertEqual(len(self.state()["steps"]), 17)

    def test_verify_failed_repair_and_pass(self):
        """[rebuild-31] [rebuild-32] [rebuild-33] [rebuild-34] [rebuild-62] A failed verification inserts a repair
        step (the total grows), docs do not start; after the repair the verification runs again."""
        self.make_target()
        self.run_until("5 verify")
        self.next()
        self.write_verdicts(overrides={"members-2": "fail"})
        code, doc = self.advance(1)
        self.assertEqual(doc["result"], "failed")
        report = read(self.target / doc["report"])
        self.assertEqual(report.split("\n")[0], "Result: failed")
        self.assertIn("`members-2` (review)", report)
        self.assertEqual((doc["step"]["label"], doc["agent"]), ("5 repair", "sdd-amber:amber-implementer"))
        self.assertIn("members-2", doc["inputs"]["failures"])
        progress = self.progress()
        self.assertEqual(progress["counts"]["steps"]["total"], 18)
        self.assertTrue([s for s in progress["steps"] if s.get("repair")])
        self.next()
        self.advance(0)
        doc = self.next()
        self.assertEqual((doc["step"]["label"], doc["step"]["attempt"]), ("5 verify", 2))
        self.write_verdicts(overrides={"tech-1": "unverified"})
        code, doc = self.advance(0)
        self.assertEqual(self.state()["result"], "passed-with-unverified")
        self.assertEqual(read(self.target / self.state()["report"]).split("\n")[0], "Result: passed-with-unverified")
        self.assertEqual(self.next()["step"]["label"], "7 docs")

    def test_verify_checks_tests_and_fingerprints(self):
        """[rebuild-31] [rebuild-F2] A failing ticked test or a changed locked file makes the verification fail."""
        self.make_target()
        self.run_until("5 verify")
        self.next()
        self.write_verdicts()
        write(self.target / "tests" / "test_members.py", "changed\n")
        code, doc = self.advance(1)
        self.assertEqual(doc["result"], "failed")
        self.assertIn("tests/test_members.py", read(self.target / doc["report"]))

    def test_verify_blocks_after_max_attempts(self):
        """[rebuild-33] [rebuild-9] After the configured number of failed verifications the run stops blocked."""
        self.make_target()
        self.run_until("5 verify")
        for _ in range(2):
            self.next()
            self.write_verdicts(overrides={"members-2": "fail"})
            self.advance(1)
            self.next()
            self.advance(0)
        self.next()
        code, doc = self.advance(1)
        self.assertEqual(doc["status"], "blocked")
        self.assertEqual(self.progress()["counts"]["steps"]["total"], 19)

    def test_report_lists_the_open_items_of_the_source(self):
        """[rebuild-config-24] [rebuild-31] The open inbox items that came with the export are in the report."""
        self.make_source()
        write(self.root / ".amber" / "inbox" / "wish.md", "A wish.\n")
        self.make_target(source=False)
        self.run_until("7 docs")
        report = read(self.target / self.state()["report"])
        self.assertIn("## Open inbox items of the source", report)
        self.assertIn(".amber/inbox/wish.md", report)

    def test_material_of_the_user_reaches_the_steps(self):
        """[rebuild-49] Files the user added to the import folder are handed to the building steps, the export's own
        files are not."""
        self.make_target()
        write(self.target / ".amber" / "rebuild" / "import" / "notes" / "screens.md", "Big buttons.\n")
        seen = {}
        for label in ("1 architecture", "1 skeleton", "2 red", "3 green", "7 docs"):
            doc = self.run_until(label)
            seen[label] = doc["inputs"].get("material")
        expected = [".amber/rebuild/import/choices.md", ".amber/rebuild/import/notes/screens.md"]
        self.assertEqual(seen, {label: expected for label in seen})
        for name in ("architecture", "variants", "skeleton", "red", "green", "docs"):
            text = read(ROOT / "skills" / "rebuild" / "phases" / (name + ".md"))
            self.assertIn("inputs.material", text, name)

    def test_planned_rule_of_the_source_is_implemented(self):
        """[rebuild-50] A rule that was only planned in the source becomes implemented when its tests pass."""
        self.make_source(members_rules=[rule("members-1", "A wish that was never built."),
                                        rule("members-2", "Names are polite.", status="implemented", since="1.0.0",
                                             verify="review")])
        self.make_target(source=False)
        self.run_until("4 refactor")
        entry = Blueprint(self.target).entry_map()["members-1"]
        self.assertEqual((entry.status, entry.since), ("implemented", "unreleased"))

    def test_unprepared_project_names_the_steps(self):
        """[rebuild-51] Without a prepared rebuild nothing changes and the message names export, copy and import."""
        self.new_project()
        code, doc, _ = self.rb("next")
        self.assertEqual(code, 2)
        text = doc["error"]["message"]
        places = [text.index(part) for part in ("/sdd-amber:rebuild-export", ".amber/rebuild/import",
                                                "/sdd-amber:rebuild-import")]
        self.assertEqual(places, sorted(places))
        self.assertFalse((self.target / ".amber" / "rebuild-state.json").exists())

    def finding(self, fid, problem, severity="high", rule="fees-1"):
        return {"id": fid, "severity": severity, "rule": rule, "file": "src/fees/fees.py", "line": 1,
                "problem": problem, "fix": "change it"}

    def loop_labels(self):
        return [label for label, _, _ in self.labels() if label.startswith("6 ")]

    def test_review_loop_fixes_once(self):
        """[rebuild-56] [rebuild-57] [rebuild-58] [rebuild-62] A finding goes to one fix; when it comes back it is not
        sent again and ends in a shortcut decision. Nothing of the review lands in the inbox."""
        self.findings_by_round = {1: [self.finding("F1", "Rounding is wrong."),
                                      self.finding("F2", "Name could be clearer.", severity="low")],
                                  2: [self.finding("F1", "Rounding is wrong.")]}
        self.make_target(review=True)
        total = len(self.next() and self.state()["steps"])
        self.run_until("6 fix 1")
        doc = self.next()
        self.assertEqual((doc["agent"], [f["id"] for f in doc["inputs"]["findings"]]),
                         ("sdd-amber:amber-implementer", ["F1"]))
        doc = self.run_until()
        self.assertEqual((doc["status"], doc["result"]), ("done", "passed"))
        self.assertEqual(self.loop_labels(), ["6 review", "6 fix 1", "6 review 2"])
        self.assertEqual(len(self.state()["steps"]), total + 2)
        review = doc["summary"]["review"]
        self.assertEqual((review["fixed"], review["unresolved"], review["low"]), (1, 1, 1))
        text = read(list((self.target / ".amber").rglob(review["decision"] + "-*.md"))[0])
        for part in ("Status: shortcut", "Rounding is wrong.", "rebuild run"):
            self.assertIn(part, text)
        self.assertEqual(list((self.target / ".amber" / "inbox").glob("review-*.md")), [])
        self.assertEqual(self.progress()["counts"]["review"]["unresolved"], 1)
        self.assertEqual(validator.validate_named(self.progress(), "progress"), [])
        self.assertEqual(validator.validate_named(doc, "run-step"), [])

    def test_fix_repeats_the_hard_checks(self):
        """[rebuild-59] A fix that breaks a verified item does not pass, even when the tests are green."""
        self.findings_by_round = {1: [self.finding("F1", "Rounding is wrong.")]}
        self.make_target(review=True)
        self.run_until("6 fix 1")
        self.next()
        self.write_verdicts(overrides={"members-2": "fail"})
        code, doc = self.advance(1)
        self.assertIn("members-2", doc["gate"]["failure"])
        self.assertEqual(doc["step"]["label"], "6 fix 1")
        self.write_verdicts()
        self.results(**{self.case_name("fees-1"): "failed"})
        self.assertIn("fees-1", self.advance(1)[1]["gate"]["failure"])
        self.results(**{self.case_name("fees-1"): "passed"})
        self.assertEqual(self.advance(0)[1]["step"]["label"], "6 review 2")

    def test_review_that_cannot_finish_does_not_block(self):
        """[rebuild-57] After the last invalid findings file the review is skipped and the rebuild goes on."""
        self.make_target(review=True)
        self.run_until("6 review")
        for _ in range(3):
            self.next()
            self.advance(1)
        self.assertEqual((self.state()["state"], self.next()["step"]["label"]), ("running", "7 docs"))

    def test_rounds_zero_switches_the_loop_off(self):
        """[rebuild-57] The setting of implement counts for the rebuild too."""
        self.make_target(review=True)
        config = self.tconfig()
        config["implement"] = {"reviewRounds": 0}
        cfg.write_config(self.target, config)
        self.assertEqual(self.run_until()["status"], "done")
        self.assertEqual([state for label, _, state in self.labels() if label == "6 review"], ["skipped"])

    def test_new_design_rules_are_checked_and_implemented(self):
        """[rebuild-60] Planned review rules outside the checklist become implemented unless a finding names them."""
        self.make_target(review=True)
        self.next()
        path = self.target / ".amber" / "layers" / "design" / "spec.md"
        rules = [rule("design-1", "Colors are calm.", verify="review"),
                 rule("design-2", "Buttons are large.", verify="review")]
        write(path, spec_text("design", rules=rules, kind="layer"))
        self.findings_by_round = {n: [self.finding("F1", "Buttons are tiny.", rule="design-2")] for n in (1, 2)}
        doc = self.run_until("6 review")
        self.assertEqual([r["id"] for r in doc["inputs"]["checkRules"]], ["design-1", "design-2"])
        doc = self.run_until()
        entries = Blueprint(self.target).entry_map()
        self.assertEqual((entries["design-1"].status, entries["design-2"].status), ("implemented", "planned"))
        self.assertEqual(doc["summary"]["reviewed"], ["design-1"])

    def test_changelog_arrives_with_the_finished_software(self):
        """[rebuild-53] [rebuild-config-44] The source's changelog is not in the root before the rebuild is done; one
        that the project has already is kept."""
        self.make_source()
        write(self.root / "CHANGELOG.md", "# Old history\n")
        for own in (None, "# Own\n"):
            with self.subTest(own=own):
                shutil.rmtree(str(self.target), ignore_errors=True)
                self.cases = {}
                self.make_target(source=False)
                target = self.target / "CHANGELOG.md"
                self.assertFalse(target.exists())
                if own:
                    write(target, own)
                self.run_until("7 docs")
                self.assertEqual(target.exists(), bool(own))
                self.assertEqual(self.run_until()["status"], "done")
                self.assertEqual(read(target), own or "# Old history\n")

    def test_notes_of_the_run_are_collected(self):
        """[rebuild-54] At the end the agents' notes are one file; the user's notes and imported items stay."""
        self.make_source()
        header = "---\nsource: architect\ndate: 2026-01-01\nkind: note\nareas: fees\n---\n\n"
        write(self.root / ".amber" / "inbox" / "architect-2026-01-01-1.md", header + "From the old project.\n")
        self.make_target(source=False)
        self.run_until("1 skeleton")
        inbox = self.target / ".amber" / "inbox"
        for text in ("Rounding is open.", "Port is assumed."):
            code, doc, _ = self.cli_json(self.target, "inbox", "add", "--kind", "note", "--areas", "fees", "--source",
                                         "architect", "--text", text)
            self.assertEqual(code, 0, doc)
        mine = write(inbox / "my-note.md", "Remember the logo.\n")
        for path in inbox.glob("*.md"):
            if path.name != "architect-2026-01-01-1.md":
                self.touch_now(path)
        self.assertEqual(self.run_until()["status"], "done")
        self.assertEqual([p.name for p in sorted(inbox.glob("architect-*.md"))], ["architect-2026-01-01-1.md"])
        self.assertTrue(mine.is_file())
        text = read(list(inbox.glob("rebuild-assumptions-*.md"))[0])
        for part in ("None.", "## Open points noted during the rebuild", "Rounding is open.", "Port is assumed."):
            self.assertIn(part, text)
        self.assertNotIn("From the old project.", text)
        self.assertEqual(text.count("source: architect"), 0)
        self.assertEqual(len(list((inbox / "archive").rglob("architect-*.md"))), 2)

    def test_review_and_docs_gates(self):
        """[rebuild-57] [rebuild-36] Review needs a valid findings file; docs need README.md, the assumptions file and
        green tests."""
        self.make_target(review=True)
        self.run_until("6 review")
        self.next()
        code, doc = self.advance(1)
        self.assertIn("wrote no findings file", doc["gate"]["failure"])
        self.do_review(self.next())
        self.advance(0)
        self.next()
        code, doc = self.advance(1)
        self.assertIn("README.md does not exist", doc["gate"]["failure"])
        self.assertIn("rebuild-assumptions", doc["gate"]["failure"])
        self.do_docs()
        self.advance(0)
        self.assertEqual(self.state()["assumptions"][0][:31], ".amber/inbox/rebuild-assumption")
        self.assertEqual(self.next()["status"], "done")

    # -- pause, resume, interruption -------------------------------------------------------------------------------
    def test_pause_and_resume_commands(self):
        """[rebuild-11] Pause and resume from the command line; advance is refused while paused."""
        self.make_target()
        self.next()
        code, doc, _ = self.rb("pause")
        self.assertEqual((code, doc["status"], doc["reason"]), (0, "paused", "paused by the user"))
        code, doc, _ = self.rb("advance")
        self.assertEqual((code, doc["error"]["code"]), (1, "run-not-running"))
        code, doc, _ = self.rb("pause")
        self.assertEqual(code, 1)
        code, doc, _ = self.rb("resume")
        self.assertEqual(doc["status"], "running")
        self.advance(0)

    def test_resume_after_interruption_in_new_process(self):
        """[rebuild-5] [rebuild-1] A new process continues from the state file at the recorded step."""
        self.make_target()
        self.run_until("2 red")
        env = dict(os.environ, PYTHONPATH=str(ROOT / "scripts"))
        out = subprocess.run([sys.executable, "-m", "sdd_amber", "rebuild", "next", "--json"], cwd=str(self.target),
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        doc = json.loads(out.stdout.decode("utf-8"))
        self.assertEqual((doc["step"]["label"], doc["step"]["area"]), ("2 red", "fees"))

    def test_fingerprints_survive_another_clone(self):
        """[rebuild-24] [rebuild-25] Without the local hash store (another clone) the hashes come from
        rebuild-state.json, so a changed test file is still detected."""
        self.make_target()
        self.run_until("3 green")
        fingerprint.store_path(self.target).unlink()
        self.next()
        self.do_green("fees")
        write(self.target / "tests" / "test_fees.py", "weakened\n")
        code, doc = self.advance(1)
        self.assertIn("tests/test_fees.py changed", doc["gate"]["failure"])


class ComparisonTests(RebuildBase):
    RULES = ["fees-1", "fees-2", "fees-F1", "members-1", "members-2"]

    def folder(self):
        return self.target / ".amber" / "layers" / "tech" / "comparisons" / "A00001"

    def design(self, variants):
        brief = ("# A00001 \u2013 overall architecture\n\n- Areas: fees, members\n- Trigger: \u2014\n- Date: 2026-12-21"
                 "\n\n## Problem\nRebuild.\n\n## Rules in scope\nAll.\n" +
                 "".join("- %s \u2013 rule\n" % r for r in self.RULES) +
                 "\n## Constraints\nNone.\n\n## Change scenarios\n| ID | Scenario |\n|---|---|\n"
                 "| S1 | A new fee type. |\n| S2 | A new family rule. |\n| S3 | A new export format. |\n")
        write(self.folder() / "brief.md", brief)
        for data in variants:
            for comp in data["components"]:
                if comp["rules"] and comp["rules"][0].startswith("fees"):
                    comp["rules"] = ["fees-1", "fees-2", "fees-F1"]
                elif comp["rules"]:
                    comp["rules"] = ["members-1", "members-2"]
            write(self.folder() / ("variant-%s.json" % data["id"]), json.dumps(data))

    def scores(self, number, order, value=3):
        metrics = json.loads(read(self.folder() / "metrics.json"))
        doc = {"pass": number, "order": order, "variants": {}}
        for letter in order:
            data = json.loads(read(self.folder() / ("variant-%s.json" % letter)))
            anchors = metrics["variants"][letter]["anchors"]
            doc["variants"][letter] = {c: {"score": anchors.get(c, 3) if c in ("K5", "K6", "K8") else (
                value if letter == "a" else 2), "evidence": "`%s` has one clear job." % first_name(data)}
                for c in CRITERIA}
        write(self.folder() / ("scores-%d.json" % number), json.dumps(doc))

    def test_free_tech_runs_comparison(self):
        """[rebuild-16] [rebuild-56] With layers/tech free the variants and judging steps run through the arch CLI;
        judge-3 is skipped when the passes agree, and the decision is recorded."""
        self.make_target(tech="free")
        doc = self.run_until("1 variants")
        self.assertEqual((doc["agent"], doc["model"]), ("sdd-amber:amber-architect", "opus"))
        self.assertEqual(doc["inputs"]["comparison"], "A00001")
        code, adv = self.advance(1)
        self.assertIn("one repair attempt", adv["gate"]["failure"])
        self.design([variant_a(), variant_b()])
        self.advance(0)
        doc = self.next()
        self.assertEqual((doc["step"]["label"], doc["agent"], doc["model"]), ("1 judge-1", "sdd-amber:amber-judge",
                                                                              "sonnet"))
        self.assertEqual(doc["inputs"]["next"]["action"], "judge")
        code, adv = self.advance(1)
        self.assertIn("scores-1.json is missing", adv["gate"]["failure"])
        self.scores(1, ["a", "b"])
        self.advance(0)
        self.next()
        self.scores(2, ["b", "a"])
        self.advance(0)
        labels = dict((label, state) for label, _, state in self.labels())
        self.assertEqual((labels["1 judge-2"], labels["1 judge-3"]), ("done", "skipped"))
        self.assertTrue(self.state()["comparison"]["decision"].startswith("D"))
        self.assertEqual(self.next()["step"]["label"], "1 architecture")

    def test_kept_tech_with_trigger(self):
        """[rebuild-16] With layers/tech kept the comparison runs only when a trigger is named at setup."""
        self.make_target()
        self.next()
        self.advance(0, "--trigger", "T2")
        doc = self.next()
        self.assertEqual(doc["step"]["label"], "1 variants")
        self.assertEqual(self.state()["comparison"]["trigger"], "T2")
        self.design([variant_a()])
        self.advance(0)
        labels = dict((label, state) for label, _, state in self.labels())
        self.assertEqual(labels["1 judge-1"], "skipped")
        self.assertEqual(self.next()["step"]["label"], "1 architecture")


if __name__ == "__main__":
    unittest.main()
