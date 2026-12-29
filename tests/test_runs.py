"""The shared run engine and ``.amber/progress.json`` (section 8.6.1), for both kinds of run."""
import json
import unittest

from helpers import ROOT, ProjectTestCase, read
from rebuild_fixture import RebuildBase

from sdd_amber.machine import validator
from sdd_amber.runs import clock, engine, history, live, progress, state as run_state
from sdd_amber.runs.phases import PHASES


def synthetic(kind="implement", areas=("fees", "members"), rules=None):
    steps = [engine.make_step("setup", "setup", "setup")]
    for area in areas:
        steps += [engine.make_step("red", "red", "red", area, "sdd-amber:amber-test-writer", "tests", "red.md"),
                  engine.make_step("green", "green", "green", area, "sdd-amber:amber-implementer", "implement",
                                   "green.md")]
        if kind == "implement":
            steps.append(engine.make_step("promote", "promote", "promote", area))
    steps += [engine.make_step("docs", "docs", "docs", None, "sdd-amber:amber-implementer", "implement"),
              engine.make_step("done", "done", "done")]
    rules = rules if rules is not None else {"fees-1": {"area": "area:fees", "state": "planned"},
                                             "members-1": {"area": "area:members", "state": "planned"}}
    state = engine.new_state(kind, "%s-state" % kind, steps, rules, [{"ref": "event:E00002"}], 3,
                             "%s-2026-12-21T09-00-00" % kind)
    state["models"] = {"tests": "sonnet", "implement": "inherit"}
    return state


class EngineTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees", "members"))
        self.clock = clock.FakeClock()
        clock.set_now(self.clock)
        self.addCleanup(clock.set_now, None)

    def finish_step(self, state, seconds):
        engine.start_current(state)
        self.clock.advance(seconds)
        engine.pass_current(state, self.root)

    def test_implement_state_and_progress_validate(self):
        """[api-48] [api-60] [rebuild-42] [rebuild-F3] One progress structure for both kinds; all 14 phase IDs in
        fixed order, unused phases skipped."""
        for kind in ("implement", "rebuild"):
            state = synthetic(kind)
            run_state.save(self.root, state)
            saved = json.loads(read(run_state.state_path(self.root, kind)))
            self.assertEqual(validator.validate_named(saved, "%s-state" % kind), [])
            doc = json.loads(read(self.root / ".amber" / "progress.json"))
            self.assertEqual(validator.validate_named(doc, "progress"), [])
            self.assertEqual([p["id"] for p in doc["phases"]], list(PHASES))
            states = {p["id"]: p["state"] for p in doc["phases"]}
            self.assertEqual(states["promote"], "skipped" if kind == "rebuild" else "pending")
            self.assertEqual(states["refactor"], "skipped")
            self.assertEqual(doc["run"]["kind"], kind)
            self.assertEqual(doc["counts"]["steps"]["total"], len(state["steps"]))
            self.assertIsNone(doc["estimate"])

    def test_progress_sections_and_states(self):
        """[api-49] The progress document has exactly the documented sections and states."""
        doc = progress.build(synthetic())
        self.assertEqual(set(doc) - {"schema", "schemaVersion", "updatedAt"},
                         {"run", "current", "percent", "counts", "phases", "steps", "rules", "estimate"})
        schema = json.loads(read(ROOT / "templates" / "schemas" / "progress.schema.json"))
        enums = []

        def walk(node):
            if isinstance(node, dict):
                if isinstance(node.get("enum"), list):
                    enums.append({v for v in node["enum"] if v is not None})
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)
        walk(schema)
        self.assertIn({"pending", "running", "done", "failed", "blocked", "skipped"}, enums)
        self.assertIn({"planned", "red", "done", "blocked"}, enums)

    def test_percentages_and_counts(self):
        """[rebuild-44] Percentages are whole numbers from finished steps and completed rules; blocked counts as
        finished for steps, not for rules."""
        state = synthetic()
        self.finish_step(state, 10)
        self.finish_step(state, 10)
        engine.start_current(state)
        engine.block_current(state, "no")
        state["rules"]["fees-1"]["state"] = "blocked"
        engine.continue_after_block(state)
        state["rules"]["members-1"]["state"] = "done"
        doc = progress.build(state, self.root)
        self.assertEqual(doc["percent"], {"steps": 3 * 100 // 9, "rules": 50})
        self.assertEqual(doc["counts"]["rules"], {"done": 1, "total": 2, "blocked": 1})
        self.assertEqual(doc["counts"]["areas"]["blocked"], 1)
        self.assertIsInstance(doc["percent"]["steps"], int)

    def test_durations_exclude_pauses(self):
        """[rebuild-45] Step durations exclude paused time; elapsedSeconds includes it."""
        state = synthetic()
        engine.start_current(state)
        self.clock.advance(100)
        engine.pause(state, "user")
        self.clock.advance(1000)
        engine.resume(state)
        self.clock.advance(50)
        engine.pass_current(state, self.root)
        self.assertEqual(state["steps"][0]["durationSeconds"], 150)
        self.assertEqual(progress.build(state)["run"]["elapsedSeconds"], 1150)
        lines = history.read(self.root)
        self.assertEqual((lines[-1]["phase"], lines[-1]["durationSeconds"], lines[-1]["kind"]), ("setup", 150,
                                                                                                 "implement"))

    def test_estimate_from_this_run(self):
        """[api-61][rebuild-46] Remaining steps times the median duration of finished steps of the same phase."""
        state = synthetic()
        self.finish_step(state, 4)       # setup
        self.finish_step(state, 300)     # red fees
        self.finish_step(state, 500)     # green fees
        self.finish_step(state, 20)      # promote fees
        doc = progress.build(state)
        est = doc["estimate"]
        # remaining: red, green, promote (members), docs, done; docs/done fall back to the median of all (160)
        self.assertEqual(est["remainingSeconds"], 300 + 500 + 20 + 160 + 160)
        self.assertEqual(est["method"], "median-step-duration")
        self.assertEqual(est["basis"], "4 finished steps of this run, 0 earlier runs")
        self.assertEqual(est["confidence"], "medium")

    def test_estimate_from_history_and_null(self):
        """[rebuild-46] Without finished steps the history of earlier runs is used; without any basis null."""
        state = synthetic()
        self.assertIsNone(progress.build(state, self.root)["estimate"])
        for phase, seconds in (("setup", 2), ("red", 100), ("green", 200), ("promote", 10), ("docs", 60),
                               ("done", 1)):
            history.append(self.root, "implement", "older-run", phase, seconds, 3)
        est = progress.build(state, self.root)["estimate"]
        self.assertEqual(est["remainingSeconds"], 2 + 100 + 200 + 10 + 100 + 200 + 10 + 60 + 1)
        self.assertEqual(est["basis"], "0 finished steps of this run, 1 earlier runs")
        self.assertEqual(est["confidence"], "medium")

    def test_confidence_levels(self):
        """[rebuild-46] low below 3, medium 3 to 9, high 10 or more finished steps of the relevant phases."""
        state = synthetic(areas=["a%d" % n for n in range(1, 13)], rules={})
        self.finish_step(state, 5)       # setup
        self.finish_step(state, 10)      # red a1
        self.assertEqual(progress.build(state)["estimate"]["confidence"], "low")
        self.finish_step(state, 10)      # green a1
        self.finish_step(state, 10)      # promote a1
        self.assertEqual(progress.build(state)["estimate"]["confidence"], "medium")
        for _ in range(3):
            for _ in range(3):
                self.finish_step(state, 10)
        self.assertEqual(progress.build(state)["estimate"]["confidence"], "high")

    def test_stalled(self):
        """[rebuild-47] Running and not updated for longer than the longest step plus 15 minutes is stalled."""
        state = synthetic()
        self.finish_step(state, 600)
        run_state.save(self.root, state)
        self.clock.advance(600 + 15 * 60)
        self.assertFalse(progress.stalled(json.loads(read(run_state.state_path(self.root, "implement")))))
        self.clock.advance(1)
        self.assertTrue(live.status_document(self.root, "implement")["stalled"])
        engine.pause(state, "user")
        self.assertFalse(progress.stalled(state))

    def test_omitted_rules(self):
        """[rebuild-48] More than 2,000 rules: the list is omitted and marked, the counts remain."""
        rules = {"fees-%d" % n: {"area": "area:fees", "state": "planned"} for n in range(1, 2002)}
        state = synthetic(rules=rules)
        run_state.save(self.root, state)
        doc = json.loads(read(self.root / ".amber" / "progress.json"))
        self.assertTrue(doc["rulesOmitted"])
        self.assertNotIn("rules", doc)
        self.assertEqual(doc["counts"]["rules"]["total"], 2001)
        self.assertEqual(len(live.status_document(self.root, "implement", full_rules=True)["rules"]), 2001)

    def test_repair_grows_total(self):
        """[rebuild-62] Only an inserted repair step changes the step total."""
        state = synthetic()
        total = len(state["steps"])
        self.finish_step(state, 1)
        engine.insert_before_current(state, engine.make_step("repair", "5 repair", "verify", repair=True))
        doc = progress.build(state)
        self.assertEqual(doc["counts"]["steps"]["total"], total + 1)
        self.assertEqual([s["n"] for s in doc["steps"]], list(range(1, total + 2)))
        self.assertTrue(doc["steps"][1]["repair"])

    def test_live_views_and_stop_hook_functions(self):
        """[hooks-19] [hooks-68] [api-62] Session text, marker and pause without progress for an implement run."""
        state = synthetic()
        self.finish_step(state, 1)
        self.finish_step(state, 1)
        engine.start_current(state)
        run_state.save(self.root, state)
        self.assertEqual(live.session_parts(self.root), ["implement 22% (green, fees)"])
        marker = live.progress_marker(self.root)
        self.assertEqual((marker["kind"], marker["step"], marker["ticked"], marker["label"]), ("implement", 3, 0,
                                                                                                "green"))
        self.assertEqual(json.loads(read(run_state.state_path(self.root, "implement")))["marker"]["step"], 3)
        self.assertEqual(live.pause_without_progress(self.root), "implement")
        saved = json.loads(read(run_state.state_path(self.root, "implement")))
        self.assertEqual((saved["state"], saved["reason"]), ("paused", "stopped without progress"))
        doc = json.loads(read(self.root / ".amber" / "progress.json"))
        self.assertEqual((doc["run"]["state"], doc["run"]["reason"]), ("paused", "stopped without progress"))
        self.assertEqual(live.session_parts(self.root), ["implement paused: run /sdd-amber:implement to resume"])
        self.assertIsNone(live.pause_without_progress(self.root))
        self.assertIsNone(live.progress_marker(self.root))


class RebuildProgressTests(RebuildBase):
    def snapshot(self):
        text = read(self.target / ".amber" / "progress.json")
        doc = json.loads(text)
        self.assertEqual(validator.validate_named(doc, "progress"), [])
        return text, doc

    def test_progress_written_at_every_state_change(self):
        """[api-F8][rebuild-41] [api-60] next, advance (fail and pass), pause, resume and the Stop hook's pause write the
        file; it always validates."""
        self.make_target()
        seen = []
        self.next()
        seen.append(self.snapshot())
        self.assertEqual(seen[-1][1]["current"]["phase"], "setup")
        actions = [lambda: self.rb("pause"), lambda: self.rb("resume"),
                   lambda: live.pause_without_progress(self.target), lambda: self.rb("resume"),
                   lambda: self.rb("advance")]
        for action in actions:
            self.clock.advance(5)
            action()
            seen.append(self.snapshot())
            self.assertNotEqual(seen[-1][0], seen[-2][0])
        self.assertEqual(seen[3][1]["run"]["reason"], "stopped without progress")
        self.assertEqual(seen[-1][1]["steps"][0]["state"], "done")
        self.clock.advance(5)
        self.next()
        self.clock.advance(5)
        self.advance(1)
        text, doc = self.snapshot()
        self.assertEqual(doc["steps"][5]["state"], "failed")
        self.assertIn("lastFailure", doc["steps"][5])
        self.assertEqual(doc["counts"]["attemptsFailed"], 1)

    def test_rebuild_run_in_status_and_session_line(self):
        """[status-34] [status-35] [hooks-73] [api-42] status.json lists the run; the session text names step and
        area."""
        self.make_target()
        self.run_until("2 red")
        self.assertEqual(live.session_parts(self.target), ["rebuild in progress: 2 red (fees)"])
        code, doc, _ = self.cli_json(self.target, "status")
        run = doc["runs"][0]
        self.assertEqual((run["kind"], run["state"], run["step"], run["area"]), ("rebuild", "running", "2 red",
                                                                               "area:fees"))
        self.assertEqual(run["details"], "file:.amber/progress.json")
        self.assertEqual(doc["nextAction"]["what"], "resume-run")

    def test_guard_info(self):
        """[hooks-57] The guard learns whether a run is running and whether the skeleton step is done."""
        self.make_target()
        self.assertIsNone(live.guard_info(self.target))
        self.run_until("1 skeleton")
        info = live.guard_info(self.target)
        self.assertEqual((info["kind"], info["skeletonDone"], info["oldCode"]), ("rebuild", False, "reference-only"))
        self.assertTrue(info["source"])
        self.play(self.next())
        self.advance(0)
        self.assertTrue(live.guard_info(self.target)["skeletonDone"])
        self.rb("pause")
        self.assertIsNone(live.guard_info(self.target))

    def test_status_command(self):
        """[api-62] [rebuild-47] `rebuild status --json` prints the live progress with the stalled flag."""
        self.make_target()
        self.run_until("2 red", seconds=30)
        code, doc, _ = self.rb("status")
        self.assertEqual(code, 0)
        self.assertFalse(doc["stalled"])
        self.assertEqual(doc["current"]["phase"], "red")
        self.assertEqual(validator.validate_named(doc, "progress"), [])
        self.clock.advance(30 + 15 * 60 + 1)
        code, doc, _ = self.rb("status")
        self.assertTrue(doc["stalled"])
        code, text, _ = __import__("helpers").run_cli(["rebuild", "status"], self.target)
        self.assertIn("STALLED", text)

    def test_phases_and_durations_of_a_rebuild(self):
        """[rebuild-42] [rebuild-45] Area phases list their areas; finished phases have durations."""
        self.make_target()
        self.run_until("2 red", seconds=40)
        text, doc = self.snapshot()
        phases = {p["id"]: p for p in doc["phases"]}
        self.assertEqual(phases["setup"]["durationSeconds"], 40)
        self.assertEqual(phases["arch-variants"]["state"], "skipped")
        self.assertEqual(phases["red"]["areas"][0], {"area": {"ref": "area:fees"}, "state": "running",
                                                     "durationSeconds": None, "attempt": 1})
        self.assertEqual(doc["current"]["agent"], "amber-test-writer")
        self.assertEqual(doc["estimate"]["confidence"], "low")


if __name__ == "__main__":
    unittest.main()
