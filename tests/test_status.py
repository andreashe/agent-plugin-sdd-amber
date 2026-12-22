"""``status``: overview, details, ``--write``, feature status and ``nextAction``."""
import json
import sys
import unittest

from helpers import DASH, ProjectTestCase, read, rule, run_cli, write

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import lastrun, validator
from sdd_amber.platform import trust as trust_mod
from sdd_amber.status import collect as collect_mod


class StatusTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees", "members"))
        self.set_spec("fees", rules=[rule("fees-1", status="implemented"), rule("fees-2"), rule("fees-3", verify="review"),
                                     rule("fees-4", status="removed", decision="D00001")],
                      fixed=[rule("fees-F1")],
                      rationale=[("fees-1", "x", "stated", "E00001"), ("fees-2", "\u2014", "not stated", "E00001")])
        self.set_spec("members", rules=[rule("members-1")], rationale=[("members-1", "x", "derived", "E00001")])
        self.write_decision("fees", "D00001")
        write(self.root / "tests" / "test_fees.py", '"""[fees-1] ok [nope-9] unknown"""\n')
        data = self.config()
        data["testPaths"] = ["tests/**"]
        self.save_config(data)
        self.reindex()

    def status(self, *args):
        code, out, err = run_cli(["status", "--json"] + list(args), self.root)
        self.assertIn(code, (0, 1, 3), err)
        return code, json.loads(out)

    def fees(self, doc):
        return [a for a in doc["details"]["areas"] if a["id"] == "fees"][0]

    def test_overview_document(self):
        """[status-4][api-42] status --json holds plugin version, blueprint, next action, rules, features and the details."""
        code, doc = self.status()
        self.assertEqual(validator.validate_named(doc, "status"), [])
        self.assertEqual(list(doc)[:5], ["schema", "schemaVersion", "pluginVersion", "generatedAt", "blueprint"])
        self.assertEqual(doc["blueprint"]["root"], str(self.root))
        self.assertEqual(doc["rules"]["planned"], 4)
        self.assertEqual(doc["rules"]["implemented"], 1)
        self.assertEqual(doc["rules"]["removed"], 1)

    def test_area_counts_and_review(self):
        """[status-7] Per area the rules by status and the number of review-only rules."""
        _, doc = self.status()
        fees = self.fees(doc)
        self.assertEqual(fees["rules"], {"planned": 3, "implemented": 1, "shortcut": 0, "removed": 1})
        self.assertEqual(fees["reviewOnly"], 1)

    def test_rules_without_tests_and_unknown_tags(self):
        """[status-8][status-9] Rules without a tagged test and tests naming unknown rules are listed."""
        _, doc = self.status()
        self.assertEqual(self.fees(doc)["withoutTest"], ["fees-2", "fees-F1"])
        self.assertEqual(doc["details"]["unknownTags"][0]["rule"], "nope-9")

    def test_rationale_counts(self):
        """[status-13] Per area the rules without a rationale entry and the rules whose reason is not stated."""
        _, doc = self.status()
        fees = self.fees(doc)
        self.assertEqual(sorted(fees["withoutRationale"]), ["fees-3", "fees-F1"])
        self.assertEqual(fees["notStated"], ["fees-2"])

    def test_long_spec_and_superseded_decisions(self):
        """[status-14][status-12] Specs above 300 lines and rules referencing superseded decisions are reported."""
        self.write_decision("fees", "D00002", slug="old", status="superseded by D00003")
        self.write_decision("fees", "D00003", slug="new", supersedes="D00002")
        self.set_spec("fees", rules=[rule("fees-1", decision="D00002")],
                      rationale=[("fees-1", "x", "stated", "E00001")], extra_lines=300)
        code, out, _ = run_cli(["status"], self.root)
        self.assertIn("fees: spec.md has 3", out)
        self.assertIn("rules reference superseded decisions: fees-1 -> D00002", out)

    def test_text_output_summary_and_area_detail(self):
        """[status-3] Without --area the summary table and problems are printed, with --area the details of that area."""
        code, out, _ = run_cli(["status"], self.root)
        self.assertIn("Area", out)
        self.assertIn("fees ", out)
        self.assertNotIn("Details for", out)
        code, out, _ = run_cli(["status", "--area", "fees"], self.root)
        self.assertIn("Details for fees:", out)
        self.assertIn("rules without a tagged test: fees-2, fees-F1", out)
        self.assertNotIn("members-1", out)
        code, out, _ = run_cli(["status", "--area", "ghost", "--json"], self.root)
        self.assertEqual((code, json.loads(out)["error"]["code"]), (1, "unknown-area"))

    def test_test_mode_message(self):
        """[status-11] The status says which test result mode is active and recommends a report in coarse mode."""
        code, out, _ = run_cli(["status"], self.root)
        self.assertIn("coarse mode", out)
        self.assertIn("configure testReport", out)
        data = self.config()
        data["testReport"] = {"format": "junit", "path": "reports/junit.xml"}
        self.save_config(data)
        code, out, _ = run_cli(["status"], self.root)
        self.assertIn("precise mode", out)
        self.assertNotIn("configure testReport", out)

    def test_run_tests_reports_failing_rules(self):
        """[status-10] With --run-tests and trusted commands, implemented rules with failing tests are listed."""
        script = ("import os; os.makedirs('reports', exist_ok=True); open('reports/junit.xml','w').write("
                  "'<testsuites><testsuite><testcase name=\"t [fees-1]\"><failure/></testcase></testsuite></testsuites>')")
        data = self.config()
        data["testCommand"] = [sys.executable, "-c", script]
        data["testReport"] = {"format": "junit", "path": "reports/junit.xml"}
        self.save_config(data)
        code, doc = self.status("--run-tests")
        self.assertIn("not trusted", doc["details"]["tests"]["unverified"])
        self.assertFalse(doc["details"]["tests"]["ran"])
        trust_mod.store_trust(self.root, data)
        code, doc = self.status("--run-tests")
        self.assertEqual(doc["details"]["tests"]["failing"], ["fees-1"])
        code, out, _ = run_cli(["status", "--run-tests"], self.root)
        self.assertIn("rules with failing tests: fees-1", out)

    def test_plain_status_writes_nothing_and_write_only_status_json(self):
        """[status-5][status-6] Plain status writes nothing; status --write rewrites only status.json."""
        run_cli(["status", "--write"], self.root)
        snap = lambda: {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snap()
        run_cli(["status"], self.root)
        run_cli(["status", "--json"], self.root)
        self.assertEqual(before, snap())
        (self.root / ".amber" / "status.json").unlink()
        before = snap()
        code, out, _ = run_cli(["status", "--write"], self.root)
        self.assertEqual(code, 0)
        after = snap()
        changed = {p.relative_to(self.root).as_posix() for p in after if before.get(p) != after[p]}
        self.assertEqual(changed, {".amber/status.json"})
        doc = json.loads(read(self.root / ".amber" / "status.json"))
        self.assertEqual(validator.validate_named(doc, "status"), [])
        self.assertNotIn("details", doc)

    def test_area_of_path(self):
        """[data-65][status-17] A file belongs to the area of its areaPaths glob, else to the area named by a path segment."""
        config = {"areaPaths": {"fees": ["src/billing/**"]}}
        areas = ["fees", "members", "events"]
        self.assertEqual(collect_mod.area_of_path(config, areas, "src/billing/calc.py"), "fees")
        self.assertEqual(collect_mod.area_of_path(config, areas, "src/members/model.py"), "members")
        self.assertIsNone(collect_mod.area_of_path(config, areas, "src/other/x.py"))


def event_text(number, kind, rules, relates=DASH):
    return ("# E%05d \u2013 Feature %d\n\n- Kind: %s\n- Date: 2026-12-21\n- Source: prompt\n- Areas: fees\n- Rules: %s\n"
            "- Decisions: \u2014\n- Comparison: \u2014\n- Relates to: %s\n\n## Summary\nx\n\n## Business reason\nx\n\n"
            "## Requirements\n| ID | Requirement | Reason | From source | Rules |\n|---|---|---|---|---|\n\n"
            "## Readiness\nx\n\n## Derived rules\n| Rule | Text when recorded |\n|---|---|\n\n## Assumptions\nNone.\n"
            % (number, number, kind, rules, relates))


class FeatureStatusTests(ProjectTestCase):
    def event(self, number, kind, rules, relates=DASH, slug="x"):
        write(self.root / ".amber" / "audit" / ("E%05d-%s-%s.md" % (number, kind, slug)),
              event_text(number, kind, rules, relates))

    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))

    def features(self):
        summary = collect_mod.feature_summary(Blueprint(self.root))
        return {f["event"]: f["status"] for f in summary["features"]}, summary["counts"]

    def test_computed_status(self):
        """[status-22][status-23][status-24] Feature status is computed from the current rules: done, partial, planned, dropped, shortcuts."""
        self.write_decision("fees", "D00001", status="shortcut")
        self.set_spec("fees", rules=[rule("fees-1", status="implemented"), rule("fees-2", status="implemented"),
                                     rule("fees-3", status="implemented"), rule("fees-4"), rule("fees-5"), rule("fees-6"),
                                     rule("fees-7", status="shortcut", decision="D00001"),
                                     rule("fees-8", status="implemented"),
                                     rule("fees-9", status="removed", decision="D00001")])
        self.event(1, "feature", "fees-1, fees-2")
        self.event(2, "feature", "fees-3, fees-4")
        self.event(3, "feature", "fees-5, fees-6")
        self.event(4, "feature", "fees-8, fees-7")
        self.event(5, "feature", "fees-9")
        statuses, counts = self.features()
        self.assertEqual(statuses["E00001"], "done")
        self.assertEqual(statuses["E00002"], "partial")
        self.assertEqual(statuses["E00003"], "planned")
        self.assertEqual(statuses["E00005"], "dropped")
        self.assertIn(statuses["E00004"], ("done", "done-with-shortcuts"))

    def test_feature_change_extends_the_rule_set(self):
        """[status-22] The rules of a feature-change event that relates to a feature belong to that feature."""
        self.set_spec("fees", rules=[rule("fees-1", status="implemented"), rule("fees-2")])
        self.event(1, "feature", "fees-1")
        self.assertEqual(self.features()[0]["E00001"], "done")
        self.event(2, "feature-change", "fees-2", relates="E00001", slug="change")
        self.assertEqual(self.features()[0], {"E00001": "partial"})

    def test_overview_counts_and_origin(self):
        """[status-15][status-16] The status shows features by status, the open ones and rules without origin."""
        self.set_spec("fees", rules=[rule("fees-1", status="implemented"), rule("fees-2"), rule("fees-3")])
        self.event(1, "feature", "fees-1, fees-2")
        code, out, _ = run_cli(["status", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual({k: v for k, v in doc["features"].items() if k != "details"},
                         {"done": 0, "partial": 1, "planned": 0, "dropped": 0})
        self.assertEqual(doc["details"]["features"][0]["status"], "partial")
        self.assertEqual(doc["details"]["rulesWithoutOrigin"], 1)
        code, out, _ = run_cli(["status"], self.root)
        self.assertIn("E00001 Feature 1 [partial]", out)
        self.assertIn("rules without origin: 1", out)


class NextActionTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))
        self.set_spec("fees", rules=[rule("fees-1")], rationale=[("fees-1", "x", "stated", "E00001")])
        self.reindex()

    def action(self):
        code, out, _ = run_cli(["status", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "status"), [])
        return doc["nextAction"]

    def test_none(self):
        """[status-32][api-69] A quiet blueprint has the next action none."""
        self.assertEqual(self.action()["what"], "none")

    def test_priority_chain(self):
        """[status-32][api-69] The next action follows the documented priority."""
        data = self.config()
        data["formatVersion"] = 2
        self.save_config(data)
        self.assertEqual(self.action()["what"], "update-plugin")
        data["formatVersion"] = 0
        self.save_config(data)
        self.assertEqual(self.action()["what"], "run-migrate")
        data["formatVersion"] = 1
        self.save_config(data)
        path = self.spec_path("fees")
        original = read(path)
        write(path, original.replace("| fees-1 | A rule. | planned |", "| fees-1 | A rule. | doing |"))
        action = self.action()
        self.assertEqual((action["what"], action["command"]), ("fix-validation", "sdd-amber validate"))
        write(path, original)
        data["testCommand"] = ["npm", "test"]
        self.save_config(data)
        self.assertEqual(self.action()["what"], "trust-commands")
        trust_mod.store_trust(self.root, data)
        write(self.root / ".amber" / "inbox" / "note.md", "# note\n")
        self.assertEqual(self.action()["what"], "run-resolve")
        data["counters"]["question"] = 1
        self.save_config(data)
        write(self.root / ".amber" / "inbox" / "questions.md",
              "## Q1 [fees] T\n- Select: text\n- Context: c\n- Evidence: e\n- Suggested: \u2014\n- Answer:\n")
        action = self.action()
        self.assertEqual((action["what"], action["who"], action["command"], action["ref"]),
                         ("answer-questions", "user", "/sdd-amber:resolve", "file:.amber/inbox/questions.md"))
        (self.root / ".amber" / "inbox" / "questions.md").unlink()
        (self.root / ".amber" / "inbox" / "note.md").unlink()
        write(self.root / ".amber" / "rebuild-state.json", json.dumps({"state": "paused", "step": "red"}))
        self.assertEqual(self.action()["what"], "resume-run")
        write(self.root / ".amber" / "rebuild-state.json", json.dumps({"state": "blocked", "reason": "stuck"}))
        self.assertEqual(self.action()["what"], "fix-blocked")
        (self.root / ".amber" / "rebuild-state.json").unlink()
        self.assertEqual(self.action()["what"], "none")

    def test_run_implement(self):
        """[status-32] Planned rules of a feature that is not done lead to run-implement."""
        write(self.root / ".amber" / "audit" / "E00001-feature-f.md", event_text(1, "feature", "fees-1"))
        self.assertEqual(self.action()["what"], "run-implement")

    def test_runs_in_status_document(self):
        """[api-42] Runs in progress appear in the project status with kind, state, step, area and progress."""
        write(self.root / ".amber" / ".state" / "implement-state.json", json.dumps({
            "state": "paused", "step": "green", "area": {"ref": "area:fees"}, "reason": "stopped without progress",
            "progress": {"done": 2, "total": 3}}))
        code, out, _ = run_cli(["status", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual(doc["runs"], [{"kind": "implement", "state": "paused", "step": "green", "area": "area:fees",
                                        "progress": {"done": 2, "total": 3}, "reason": "stopped without progress",
                                        "details": "file:.amber/progress.json"}])
        self.assertEqual(validator.validate_named(doc, "status"), [])

    def test_last_runs_in_status_document(self):
        """[api-42] The last runs of skills are listed with time, result and a reference to their file."""
        lastrun.write_last_run(self.root, "resolve", "2026-12-21T08:00:00+01:00", "2026-12-21T08:01:00+01:00", "ok", "done")
        code, out, _ = run_cli(["status", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual(doc["lastRuns"]["resolve"]["result"], "ok")
        self.assertEqual(doc["lastRuns"]["resolve"]["details"], "file:.amber/.state/last-run/resolve.json")


class SkillProgressTests(ProjectTestCase):
    def progress(self):
        data = json.loads(read(self.root / ".amber" / "progress.json"))
        self.assertEqual(validator.validate_named(data, "progress"), [])
        return data

    def test_skill_progress_from_preflight_to_last_run(self):
        """[status-29] preflight begins the progress of a skill, phase step moves it, last-run ends it."""
        self.make_blueprint()
        run_cli(["preflight", "--skill", "resolve", "--json"], self.root)
        self.assertEqual(self.progress()["run"]["kind"], "resolve")
        run_cli(["phase", "step", "apply"], self.root)
        data = self.progress()
        self.assertEqual((data["current"]["phase"], data["current"]["label"]), ("skill", "apply"))
        run_cli(["last-run", "--skill", "resolve", "--result", "ok", "--summary", "done"], self.root)
        data = self.progress()
        self.assertEqual((data["run"]["state"], data["current"], data["percent"]["steps"]), ("done", None, 100))

    def test_nested_skill_keeps_the_outer_progress_and_runs_own_the_file(self):
        """[status-29] [status-30] A nested skill does not replace the open progress; an open run owns the file."""
        self.make_blueprint()
        run_cli(["preflight", "--skill", "resolve", "--json"], self.root)
        run_cli(["preflight", "--skill", "architect", "--json"], self.root)
        self.assertEqual(self.progress()["run"]["kind"], "resolve")
        run_cli(["last-run", "--skill", "architect", "--result", "ok", "--summary", "x"], self.root)
        self.assertEqual(self.progress()["run"]["state"], "running")
        write(self.root / ".amber" / ".state" / "implement-state.json", json.dumps({"state": "running", "steps": []}))
        before = read(self.root / ".amber" / "progress.json")
        run_cli(["phase", "step", "ask"], self.root)
        self.assertEqual(read(self.root / ".amber" / "progress.json"), before)


if __name__ == "__main__":
    unittest.main()
