"""Coverage of wishes: lines of a wish, the reviewer's verdicts, the release stop and the test strength check."""
import json
import sys
import unittest
from unittest import mock

from helpers import DASH, ProjectTestCase, read, rule, run_cli, write
from implement_fixture import ImplementBase
from test_audit import AuditBase

from sdd_amber.audit import evidence, lines as wish_lines
from sdd_amber.implement import strength
from sdd_amber.machine import validator


class WishBase(AuditBase):
    name = "request-2026-12-21-1.md"

    def setUp(self):
        super().setUp()
        self.reindex()

    def lines(self, *args, expect=None):
        code, out, err = run_cli(["audit", "lines", self.name, "--json"] + list(args), self.root)
        if expect is not None:
            self.assertEqual(code, expect, out + err)
        return json.loads(out)

    def states(self):
        return {row["line"]: row["state"] for row in self.lines()["lines"]}

    def add_event(self, items=None):
        code, out, err = run_cli(
            ["audit", "new", "--kind", "feature", "--title", "Family discount", "--rules", "fees-2, fees-3, members-1",
             "--summary", "Bigger households are charged less.", "--source", "inbox:archive/2026-12-21/" + self.name,
             "--source-file", str(self.note), "--requirements-file", self.req_file(items or self.good_requirements()),
             "--json"], self.root)
        self.assertEqual(code, 0, out + err)
        return json.loads(out)["requirements"]

    def check(self, verdicts=None, requirements=None):
        doc = self.lines()
        given = verdicts or {}
        write(self.root / doc["checkFile"], json.dumps({
            "requirements": doc["requirements"] if requirements is None else requirements,
            "lines": [{"line": row["line"], "verdict": given.get(row["line"], "met"),
                       "problem": "The limit is lost." if row["line"] in given else None} for row in doc["lines"]]}))

    def archive(self, *args):
        return run_cli(["inbox", "archive", self.name, "--json"] + list(args), self.root)


class WishLineTests(WishBase):
    def test_content_lines(self):
        """[resolve-62] Front matter, comments, rulers and headings with text are no content; a lone heading is."""
        text = ("---\nsource: human\n---\n# Title\n\nfirst\n<!-- hidden\nstill hidden -->\n---\n- second\n"
                "## Dark mode\n## Export\ntext\n## Last one\n")
        self.assertEqual(wish_lines.content_lines(text), [6, 10, 11, 13, 14])
        self.assertEqual(wish_lines.parse_numbers("3-5, 8"), [3, 4, 5, 8])
        self.assertRaises(ValueError, wish_lines.parse_numbers, "5-3")

    def test_lines_need_a_requirement_or_a_reason(self):
        """[resolve-62][api-80] Lines are open until a requirement names them or a reason is recorded; no text is shown."""
        doc = self.lines(expect=1)
        self.assertEqual(validator.validate_named(doc, "audit-lines"), [])
        self.assertEqual({row["line"]: row["state"] for row in doc["lines"]}, {8: "open", 9: "open", 10: "open"})
        items = self.good_requirements()
        items[2]["from"] = None
        self.add_event(items)
        self.assertEqual(self.states(), {8: "unchecked", 9: "unchecked", 10: "open"})
        doc = self.lines("--settle", "10", "--reason", "The invoice rule exists already.")
        self.assertEqual(doc["lines"][2]["state"], "unchecked")
        self.assertNotIn("twenty percent", json.dumps(doc))
        self.assertEqual(run_cli(["audit", "lines", self.name, "--settle", "10"], self.root)[0], 2)
        self.assertEqual(run_cli(["audit", "lines", self.name, "--settle", "99", "--reason", "x"], self.root)[0], 1)

    def test_a_changed_wish_starts_again(self):
        """[resolve-62] When the text of the note changes, earlier records no longer count."""
        self.add_event()
        write(self.note, read(self.note) + "Another wish.\n")
        self.assertEqual(set(self.states().values()), {"open"})

    def test_prompt_lines_are_reported(self):
        """[resolve-62] audit new names the lines of a prompt that no requirement uses."""
        write(self.root / ".amber" / ".state" / "audit-draft-source.md", "Give big households a discount.\nShow it in red.\n")
        items = [{"text": "Large families pay less.", "reason": None, "from": {"source": 0, "lines": [1]},
                  "type": "rule", "rules": ["fees-2"]}]
        code, out, err = run_cli(["audit", "new", "--kind", "feature", "--title", "Less", "--rules", "fees-2", "--summary",
                                  "Bigger groups are charged less.", "--source", "prompt", "--requirements-file",
                                  self.req_file(items), "--json"], self.root)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(json.loads(out)["uncoveredLines"], [2])


class WishCheckTests(WishBase):
    def test_verdicts_settle_lines(self):
        """[resolve-63] Only met settles a line, and only for exactly the requirements that were compared."""
        ids = self.add_event()
        self.check({9: "different"})
        self.assertEqual(self.states(), {8: "ok", 9: "rejected", 10: "ok"})
        self.check({9: "unsure"})
        self.assertEqual(self.states()[9], "rejected")
        self.check(requirements=ids[:1])
        self.assertEqual(set(self.states().values()), {"unchecked"})
        self.check()
        self.assertTrue(self.lines(expect=0)["complete"])

    def test_archive_refuses_gaps(self):
        """[resolve-64] A wish with unsettled lines stays; a complete one leaves and is recorded."""
        code, out, _ = self.archive()
        self.assertEqual((code, json.loads(out)["error"]["code"]), (1, "wish-not-covered"))
        self.assertIn("8, 9, 10", json.loads(out)["error"]["message"])
        self.assertTrue(self.note.exists())
        self.add_event()
        self.assertEqual(self.archive()[0], 1)
        self.check()
        self.assertEqual(self.archive()[0], 0)
        self.assertFalse(self.note.exists())
        stored = json.loads(read(self.root / evidence.PATH))
        self.assertEqual(validator.validate_named(stored, "evidence"), [])
        self.assertEqual([w["acceptedLines"] for w in stored["wishes"].values()], [[]])

    def test_the_user_can_accept_gaps(self):
        """[resolve-64][data-97] --accept-gaps archives the wish and records the lines, without their text."""
        self.assertEqual(self.archive("--accept-gaps")[0], 0)
        text = read(self.root / evidence.PATH)
        self.assertEqual([w["acceptedLines"] for w in json.loads(text)["wishes"].values()], [[8, 9, 10]])
        self.assertNotIn("percent", text)

    def test_only_wishes_are_checked(self):
        """[resolve-66] Notes of the plugin itself are not checked, and the setting switches the check off."""
        write(self.note, NOTE_OF_REVIEW)
        self.assertFalse(self.lines(expect=0)["required"])
        self.assertEqual(self.archive()[0], 0)
        write(self.note, "a wish without a header\n")
        self.assertEqual(self.archive()[0], 1)
        config = self.config()
        config["resolve"] = {"wishCheck": False}
        self.save_config(config)
        self.assertEqual(self.archive()[0], 0)

    def test_skill_corrects_once_then_asks(self):
        """[resolve-65][resolve-67] The skill text: one correction, one more check, then a question; short results only."""
        from helpers import ROOT
        text = read(ROOT / "skills" / "resolve" / "SKILL.md")
        section = text[text.index("## Wish check"):text.index("## Step 3")]
        for part in ("Never a third time", "**one** question", "The file stays in the inbox", "never use `--accept-gaps`",
                     "sdd-amber:amber-reviewer"):
            self.assertIn(part, section)
        self.assertIn("never read inbox files", text)
        self.assertIn("## Mode wish check", read(ROOT / "agents" / "amber-reviewer.md"))


NOTE_OF_REVIEW = "---\nsource: review\ndate: 2026-12-21\nkind: finding\nareas: \n---\n\nSomething is slow.\n"


class PlaceTests(ProjectTestCase):
    def test_places(self):
        """[data-98] A place is current while its lines stand anywhere in the file; bad places are refused."""
        path = write(self.root / "src" / "a.py", "one\ntwo\nthree\n")
        place, problem = evidence.parse_place(self.root, "src/a.py:2-3")
        self.assertIsNone(problem)
        write(path, "zero\nzero\none\n    two\nthree\n")
        self.assertTrue(evidence.is_current(self.root, place))
        write(path, "one\n2\nthree\n")
        self.assertFalse(evidence.is_current(self.root, place))
        path.unlink()
        self.assertFalse(evidence.is_current(self.root, place))
        write(self.root / ".amber" / "x.md", "x\n")
        for bad in ("src/a.py", "src/none.py:1", "../x.py:1", ".amber/x.md:1"):
            self.assertIsNotNone(evidence.parse_place(self.root, bad)[1], bad)


class VerdictTests(ImplementBase):
    def setUp(self):
        super().setUp()
        config = self.config()
        config["implement"] = {"reviewRounds": 2}
        self.save_config(config)
        self.override = {}

    def verdicts(self, doc, findings):
        self.asked = getattr(self, "asked", []) + [doc["inputs"]["verdictRules"]]
        return [self.override.get(v["rule"], v) for v in super().verdicts(doc, findings)]

    def until_review(self):
        self.start()
        doc = self.inext()
        while doc["status"] == "running" and doc["step"]["id"] != "review":
            self.play(doc)
            self.iadvance()
            doc = self.inext()
        return doc

    def finding(self, rule_id):
        return {"id": "F1", "severity": "high", "rule": rule_id, "file": "runner.py", "line": 1, "problem": "Wrong.",
                "fix": "x"}

    def gate(self, doc, body):
        write(self.root / doc["inputs"]["findingsFile"], json.dumps(body))
        return self.iadvance()[1]["gate"]

    def test_every_rule_of_the_run_needs_a_verdict(self):
        """[implement-30] Exactly the rules of the run are asked for; missing, unproven and unfounded verdicts fail."""
        doc = self.until_review()
        wanted = ["fees-1", "fees-2", "fees-F1", "members-1", "members-2"]
        self.assertEqual(sorted(doc["inputs"]["verdictRules"]), wanted)
        good = [{"rule": r, "verdict": "met", "places": self.places(r)} for r in wanted]
        gate = self.gate(doc, {"findings": [], "verdicts": good[1:]})
        self.assertFalse(gate["passed"])
        self.assertIn("no valid verdict for: fees-1", gate["failure"])
        self.assertIn("endLine", gate["failure"])
        bad = [dict(good[0], places=[{"file": "nowhere.py", "line": 1}]), dict(good[1], verdict="not-met")] + good[2:]
        gate = self.gate(doc, {"findings": [], "verdicts": bad})
        self.assertIn("nowhere.py does not exist", gate["failure"])
        self.assertIn("not-met needs a finding", gate["failure"])
        extra = good + [{"rule": "tech-99", "verdict": "bogus"}]
        self.assertTrue(self.gate(doc, {"findings": [], "verdicts": extra})["passed"])

    def test_evidence_is_kept(self):
        """[data-97][implement-32] The verdicts are stored; an unsure rule verified by review stays planned."""
        self.override["members-2"] = {"rule": "members-2", "verdict": "unsure", "places": []}
        self.start()
        last = self.run_all()
        self.assertEqual(last["summary"]["reviewed"], [])
        self.assertEqual([k["rule"] for k in last["summary"]["reviewOpen"]], ["members-2"])
        stored = json.loads(read(self.root / evidence.PATH))
        self.assertEqual(validator.validate_named(stored, "evidence"), [])
        self.assertEqual(stored["rules"]["fees-1"]["places"][0]["file"], "runner.py")
        self.assertEqual(stored["rules"]["members-2"]["verdict"], "unsure")

    def test_later_rounds_ask_only_what_may_have_changed(self):
        """[implement-31] Round 2 asks only for the rule of the fixed finding."""
        self.findings_by_round = {1: [self.finding("fees-1")]}
        self.start()
        self.assertEqual(self.run_all()["status"], "done")
        self.assertEqual(self.asked[1], ["fees-1"])


class StrengthStepTests(VerdictTests):
    def setUp(self):
        super().setUp()
        config = self.config()
        config["implement"]["testStrength"] = {"enabled": True}
        self.save_config(config)

    # the inherited tests run again with the step switched on; the check itself is replaced
    def run(self, result=None):
        outcome = {"strong": [], "weak": {}, "notChecked": {}, "problem": None}
        with mock.patch.object(strength, "check", return_value=outcome) as self.check:
            return super().run(result)

    def test_off_by_default(self):
        """[implement-33] Without the setting there is no strength step."""
        config = self.config()
        config["implement"].pop("testStrength")
        self.save_config(config)
        self.start()
        last = self.run_all()
        self.assertFalse(self.check.called)
        self.assertNotIn("testStrength", last["summary"])

    def outcomes(self, second):
        first = {"strong": ["fees-2"], "weak": {"fees-1": [{"file": "runner.py", "line": 2}]}, "notChecked": {},
                 "problem": None}
        self.check.side_effect = [first, dict({"strong": [], "weak": {}, "notChecked": {}, "problem": None}, **second)]

    def test_weak_rule_goes_to_the_test_writer_once(self):
        """[implement-34] A weak rule gets one strengthen step and a second check; then it is strong."""
        self.outcomes({"strong": ["fees-1"]})
        self.start()
        last = self.run_all()
        labels = [s["id"] for s in self.state()["steps"]]
        self.assertEqual(labels[-4:], ["strength", "strengthen", "strength", "done"])
        self.assertEqual(self.check.call_args_list[1][0][3], ["fees-1"])
        self.assertEqual(last["summary"]["testStrength"]["weak"], {})
        self.assert_progress_valid()

    def test_rule_that_stays_weak_is_recorded(self):
        """[implement-34] Still weak: it is an open finding of the run and marked in the evidence."""
        self.outcomes({"weak": {"fees-1": [{"file": "runner.py", "line": 2}]}})
        self.start()
        last = self.run_all()
        self.assertEqual(last["status"], "done")
        self.assertEqual(last["summary"]["review"]["unresolved"], 1)
        self.assertTrue(json.loads(read(self.root / evidence.PATH))["rules"]["fees-1"]["weakTest"])

    def test_a_second_check_that_reaches_nothing_clears_nothing(self):
        """[implement-35] When the time ends before the second check of a rule, it stays weak; the run ends."""
        self.outcomes({"notChecked": {"fees-1": "time"}, "problem": "time"})
        self.start()
        last = self.run_all()
        self.assertEqual((last["status"], list(last["summary"]["testStrength"]["weak"])), ("done", ["fees-1"]))


RUN = '''import os, sys
sys.path.insert(0, %s)
sys.dont_write_bytecode = True
from src.price import price
checks = {"fees-1": lambda: price(3) == 90, "fees-2": lambda: price(1) > 0}
rows, bad = [], 0
for name, check in checks.items():
    good = check()
    bad += not good
    rows.append('<testcase classname="t" name="[%%s] x">%%s</testcase>' %% (name, "" if good else '<failure message="x"/>'))
os.makedirs("reports", exist_ok=True)
open("reports/junit.xml", "w").write("<testsuites><testsuite>%%s</testsuite></testsuites>" %% "".join(rows))
sys.exit(1 if bad else 0)
'''


class StrengthCheckTests(ProjectTestCase):
    CODE = "def price(count):\n    # 30 per child\n    return 30 * count\n\n\ndef name():\n    return 'x'\n"

    def setUp(self):
        super().setUp()
        write(self.root / "src" / "__init__.py", "")
        self.code = write(self.root / "src" / "price.py", self.CODE)
        write(self.root / "run.py", RUN % "os.getcwd()")
        self.settings = {"testCommand": [sys.executable, "run.py"], "testPaths": ["tests/**"],
                         "testReport": {"format": "junit", "path": "reports/junit.xml"},
                         "testRuleTagPattern": r"\[(?P<rule>[a-z][a-z0-9-]*-F?[0-9]+)\]"}
        self.places = {r: {"places": [{"file": "src/price.py", "line": 1, "endLine": 3}]} for r in ("fees-1", "fees-2")}

    def check(self, **kwargs):
        return strength.check(self.root, self.settings, self.places, ["fees-1", "fees-2"], **kwargs)

    def test_strong_and_weak_tests(self):
        """[implement-33] An exact test notices the change, a vague one does not; the project stays untouched."""
        before = sorted(p.name for p in self.root.rglob("*"))
        result = self.check()
        self.assertEqual((result["strong"], list(result["weak"]), result["problem"]), (["fees-1"], ["fees-2"], None))
        self.assertEqual(result["weak"]["fees-2"], [{"file": "src/price.py", "line": 3}])
        self.assertEqual(read(self.code), self.CODE)
        self.assertEqual(sorted(p.name for p in self.root.rglob("*")), before)

    def test_tests_that_use_other_code_are_reported(self):
        """[implement-35] When the tests load the code of the project instead of the copy, nothing is concluded."""
        write(self.root / "run.py", RUN % repr(str(self.root)))
        result = self.check()
        self.assertIn("do not use the code of the copy", result["problem"])
        self.assertEqual((result["strong"], result["weak"], sorted(result["notChecked"])), ([], {}, ["fees-1", "fees-2"]))

    def test_failing_tests_in_the_copy_are_reported(self):
        """[implement-35] When the tests do not pass in the untouched copy, nothing is concluded."""
        write(self.code, self.CODE.replace("30 *", "31 *"))
        self.assertIn("do not pass in a copy", self.check()["problem"])

    def test_report_outside_the_project(self):
        """[implement-35] A report with a path outside the copy stops the check before any test runs."""
        self.settings["testReport"]["path"] = str(self.root / "reports" / "junit.xml")
        self.assertIn("outside the project", self.check(tester=None)["problem"])

    def test_time_limit(self):
        """[implement-35] The rules not reached within the time are named."""
        with mock.patch.object(strength, "settings", return_value={
                "enabled": True, "mutations": 3, "maxMinutes": 0}):
            result = self.check()
        self.assertIn("time limit", result["problem"])
        self.assertEqual(sorted(result["notChecked"]), ["fees-1", "fees-2"])

    def test_settings_and_changes(self):
        """[implement-33] Off by default with 3 changes and 5 minutes; texts and comments are never changed."""
        self.assertEqual(strength.settings({}), {"enabled": False, "mutations": 3, "maxMinutes": 5})
        self.assertEqual(strength.change_line("if a >= 5:"), "if a < 5:")
        self.assertEqual(strength.change_line("limit = 5"), "limit = 6")
        self.assertIsNone(strength.change_line("# limit = 5"))
        self.assertIsNone(strength.change_line("name = 'a == 5'"))


class ReleaseGateTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))
        self.specs()
        write(self.root / "tests" / "t.py", "# [fees-1]\n")
        write(self.root / "src" / "a.py", "one\ntwo\n")
        config = self.config()
        config.update({"projectVersion": "1.0.0", "testPaths": ["tests/**"]})
        self.save_config(config)
        self.first = self.event("Now", ["fees-1", "fees-2", "fees-3"])
        self.old = self.event("Old", ["fees-4", "fees-5"])

    def specs(self, second="planned"):
        self.set_spec("fees", rules=[
            rule("fees-1", "A child pays 30 EUR.", status="implemented", since="unreleased"),
            rule("fees-2", "Families pay less.", status=second, since=DASH if second == "planned" else "unreleased"),
            rule("fees-3", "Texts are polite.", status="implemented", since="unreleased", verify="review"),
            rule("fees-4", "Old rule.", status="implemented", since="1.0.0"),
            rule("fees-5", "Never built.")])
        self.reindex()

    def event(self, title, rules):
        write(self.root / ".amber" / ".state" / "audit-draft-source.md", "unrelated words\n")
        path = write(self.tmp / "r.json", json.dumps([
            {"text": "Expectation number %d of %s." % (n, title), "reason": None, "from": None, "type": "rule", "rules": [r]}
            for n, r in enumerate(rules, 1)]))
        code, out, err = run_cli(["audit", "new", "--kind", "feature", "--title", title, "--rules", ",".join(rules),
                                  "--source", "prompt", "--summary", "Something is defined.", "--requirements-file",
                                  str(path), "--json"], self.root)
        self.assertEqual(code, 0, out + err)
        return json.loads(out)["requirements"]

    def json(self, *args):
        code, out, err = run_cli(list(args) + ["--json"], self.root)
        return code, json.loads(out or err)

    def prove_all(self):
        self.specs(second="implemented")
        write(self.root / "tests" / "t.py", "# [fees-1] [fees-2]\n")
        code, doc = self.json("rules", "promote", "fees-3", "--reviewed", "--evidence", "src/a.py:2")
        self.assertEqual(code, 0, doc)

    def test_coverage_names_the_gaps(self):
        """[api-78][api-79] Unbuilt, untested and unproven rules are open with the reason; only new features count."""
        code, doc = self.json("audit", "coverage")
        self.assertEqual((code, validator.validate_named(doc, "audit-coverage")), (1, []))
        rows = {r["id"]: r for f in doc["features"] for r in f["requirements"]}
        self.assertEqual({k: v["state"] for k, v in rows.items()},
                         dict(zip(self.first, ("proven", "open", "open"))))
        self.assertIn("not built", rows[self.first[1]]["gaps"][0]["reason"])
        self.assertIn("without a named place", rows[self.first[2]]["gaps"][0]["reason"])
        self.assertEqual(len(self.json("audit", "coverage", "--all")[1]["features"]), 2)
        self.prove_all()
        self.assertEqual(self.json("audit", "coverage")[0], 0)
        write(self.root / "src" / "a.py", "one\n2\n")
        self.assertIn("changed since", json.dumps(self.json("audit", "coverage")[1]))
        write(self.root / "tests" / "t.py", "")
        self.assertIn("no tagged test", json.dumps(self.json("audit", "coverage")[1]))

    def test_coverage_can_run_the_tests(self):
        """[api-78] --run-tests counts failing tests; without a test command the result is unverified."""
        self.prove_all()
        self.assertEqual(self.json("audit", "coverage", "--run-tests")[0], 3)
        config = self.config()
        config["testCommand"] = [sys.executable, "-c", "raise SystemExit(1)"]
        self.save_config(config)
        code, doc = self.json("audit", "coverage", "--run-tests")
        self.assertEqual((code, doc["summary"]["open"]), (1, 2))

    def test_release_stops(self):
        """[release-18] Open requirements of a feature in the release block it, old gaps do not."""
        doc = self.json("changelog")[1]
        self.assertEqual(validator.validate_named(doc, "changelog"), [])
        self.assertTrue(doc["blocked"])
        self.assertEqual([r["id"] for r in doc["coverage"]["openRequirements"]], self.first[1:])
        code, out = self.json("changelog", "--apply", "1.1.0")
        self.assertEqual((code, out["error"]["code"]), (1, "not-covered"))
        self.assertEqual(self.config()["projectVersion"], "1.0.0")
        self.prove_all()
        self.assertFalse(self.json("changelog")[1]["blocked"])
        self.assertEqual(self.json("changelog", "--apply", "1.1.0")[0], 0)

    def test_the_user_accepts_a_gap(self):
        """[release-19] Every open requirement must be named; acceptance is recorded; the setting switches it off."""
        self.assertEqual(self.json("changelog", "--apply", "1.1.0", "--accept-open", self.first[1])[0], 1)
        self.assertEqual(self.json("changelog", "--apply", "1.1.0", "--accept-open", self.old[1])[0], 1)
        self.assertEqual(self.json("changelog", "--apply", "1.1.0", "--accept-open", ",".join(self.first[1:]))[0], 0)
        self.assertEqual(json.loads(read(self.root / evidence.PATH))["accepted"],
                         {self.first[1]: "1.1.0", self.first[2]: "1.1.0"})
        self.specs()
        config = self.config()
        config["release"] = {"requireCoverage": False}
        self.save_config(config)
        self.assertFalse(self.json("changelog")[1]["blocked"])

    def test_status_shows_the_proof(self):
        """[status-36] status counts the requirements of the next release and names the open ones."""
        doc = self.json("status")[1]
        self.assertEqual(validator.validate_named(doc, "status"), [])
        self.assertEqual((doc["coverage"]["proven"], doc["coverage"]["openRequirements"]), (1, self.first[1:]))
        self.assertIn("Next release: 1 requirement(s) proven, 2 open", run_cli(["status"], self.root)[1])

    def test_audit_command_list(self):
        """[api-F14] The audit group offers lines and coverage."""
        for name in ("lines", "coverage"):
            self.assertEqual(run_cli(["audit", name, "--help"], self.root)[0], 0)


if __name__ == "__main__":
    unittest.main()
