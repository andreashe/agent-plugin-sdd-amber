"""Dispatcher, ``preflight``, ``trust`` and ``rules promote``."""
import ast
import json
import os
import re
import sys
import time
import unittest

from helpers import DASH, ROOT, ProjectTestCase, read, rule, run_cli, write

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.cli import registry, build_parser
from sdd_amber.machine import validator
from sdd_amber.platform import trust as trust_mod

SPEC_COMMANDS = ["preflight", "init-blueprint", "area add", "layer add", "detect", "trust", "validate", "index", "get",
                 "export", "status", "audit new", "audit show", "audit status", "decision new", "decision show",
                 "decision renumber", "rules promote", "inbox status", "inbox answer", "inbox add", "inbox number",
                 "inbox take-requests", "inbox archive", "inventory", "history-extract", "presets list",
                 "presets install", "changelog", "migrate", "progress", "fingerprint", "api-diff", "golden",
                 "lock-tests", "arch new", "arch metrics", "arch score", "arch record", "arch status",
                 "implement start", "implement next", "implement advance", "implement status", "implement pause",
                 "implement resume", "implement abort", "rebuild config", "rebuild export", "rebuild import", "rebuild next",
                 "rebuild advance", "rebuild status", "rebuild pause", "rebuild resume", "rebuild clean",
                 "notify send", "notify status", "notify session", "hook session-start", "hook pre-tool", "hook post-edit", "hook stop", "last-run", "phase step"]
BUILT_NOW = ["preflight", "init-blueprint", "area add", "layer add", "detect", "trust", "validate", "index", "status",
             "decision new", "decision show", "decision renumber", "rules promote", "get", "export", "audit new",
             "audit show", "audit status", "inbox status", "inbox answer", "inbox add", "inbox number",
             "inbox take-requests", "inbox archive", "last-run", "inventory", "history-extract", "presets list",
             "presets install", "changelog", "migrate", "progress", "fingerprint", "api-diff", "golden", "lock-tests",
             "notify send", "notify status", "notify session"]


class DispatcherTests(ProjectTestCase):
    def test_one_program_with_the_specified_subcommands(self):
        """[api-1][api-F10] All functions are subcommands of one program and only specified names are registered."""
        build_parser()
        names = set(registry.REGISTRY)
        self.assertTrue(set(BUILT_NOW) <= names, set(BUILT_NOW) - names)
        self.assertTrue(names <= set(SPEC_COMMANDS), names - set(SPEC_COMMANDS))

    def test_usage_errors_exit_two(self):
        """[api-10] Wrong arguments mean the command could not run: exit code 2, an error document with --json."""
        self.make_blueprint()
        for args in (["nonsense"], ["decision"], ["decision", "new"], ["trust", "--bogus"]):
            code, out, err = run_cli(args, self.root)
            self.assertEqual(code, 2, args)
            self.assertEqual(out, "")
            self.assertTrue(err)
        code, out, err = run_cli(["decision", "new", "--json", "--bogus"], self.root)
        doc = json.loads(out)
        self.assertEqual((code, doc["error"]["code"]), (2, "usage"))
        self.assertEqual(validator.validate_named(doc, "error"), [])

    def test_failing_commands_print_the_error_document(self):
        """[api-12] With --json a failing command still prints sdd-amber/error with code, message and ref."""
        self.make_blueprint()
        code, out, err = run_cli(["decision", "show", "D00001", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(doc["schema"], "sdd-amber/error")
        self.assertEqual(doc["error"]["ref"], "decision:D00001")
        self.assertEqual(err, "")
        code, out, err = run_cli(["decision", "show", "D00001"], self.root)
        self.assertEqual((code, out), (1, ""))
        self.assertIn("no decision record D00001", err)

    def test_no_blueprint_exit_two(self):
        """[api-10] No blueprint: exit code 2 and a pointer to /sdd-amber:init."""
        lonely = self.tmp / "none"
        lonely.mkdir()
        code, out, err = run_cli(["status"], lonely)
        self.assertEqual(code, 2)
        self.assertIn("/sdd-amber:init", err)

    def test_changes_are_logged_and_status_refreshed(self):
        """[api-6][api-5] A changing command appends a change-log line, prints the changed files and refreshes status.json."""
        self.make_blueprint(areas=())
        code, out, _ = run_cli(["--skill", "init", "area", "add", "events"], self.root)
        self.assertEqual(code, 0)
        self.assertIn("changed files:\n", out)
        lines = read(self.root / ".amber" / ".state" / "log.jsonl").strip().split("\n")
        entry = json.loads(lines[-1])
        self.assertEqual((entry["command"], entry["skill"], entry["result"]), ("area add", "init", "ok"))
        self.assertIn("file:.amber/behavior/events/spec.md", entry["changed"])
        self.assertEqual(validator.validate_named(entry, "log-entry"), [])
        status = json.loads(read(self.root / ".amber" / "status.json"))
        self.assertEqual(validator.validate_named(status, "status"), [])
        run_cli(["validate"], self.root)
        self.assertEqual(len(read(self.root / ".amber" / ".state" / "log.jsonl").strip().split("\n")), len(lines))

    def test_cwd_option_and_nested_directory(self):
        """[data-1] The blueprint is found from a nested directory and with -C."""
        self.make_blueprint()
        nested = self.root / "src" / "deep dir"
        nested.mkdir(parents=True)
        code, out, _ = run_cli(["validate"], nested)
        self.assertEqual(code, 0)
        code, out, _ = run_cli(["-C", str(nested), "validate", "--json"], self.tmp)
        self.assertEqual(json.loads(out)["result"], "pass")

    def test_every_json_output_validates(self):
        """[api-39] Every --json output validates against its shipped schema."""
        self.make_blueprint()
        cases = [(["validate"], "validate"), (["status"], "status"), (["preflight", "--skill", "status"], "preflight"),
                 (["trust", "--check"], "trust"), (["detect"], "detect"), (["index"], "command-result"),
                 (["area", "add", "x"], "command-result"),
                 (["decision", "new", "--area", "x", "--title", "t"], "command-result")]
        for args, schema in cases:
            code, out, err = run_cli(args + ["--json"], self.root)
            self.assertIn(code, (0, 1), (args, err))
            self.assertEqual(validator.validate_named(json.loads(out), schema), [], args)

    def test_no_network_and_no_git_writes(self):
        """[api-70][tech-20][integrations-29] Only the notify module imports a network module and runs no git command except read-only ones."""
        forbidden = {"socket", "urllib", "http", "ftplib", "smtplib", "ssl", "requests", "xmlrpc", "telnetlib"}
        git_verbs = re.compile(r'"git"\s*,\s*"([a-z-]+)"')
        allowed = {"status", "diff", "log", "ls-files", "rev-parse"}
        for path in (ROOT / "scripts" / "sdd_amber").rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.Import):
                    names = [alias.name.split(".")[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    names = [node.module.split(".")[0]]
                else:
                    continue
                if path.parent.name != "notify":
                    self.assertFalse(forbidden & set(names), (path, names))
            for verb in git_verbs.findall(source):
                self.assertIn(verb, allowed, path)

    def test_python_39_and_standard_library_only(self):
        """[tech-10][tech-1][integrations-25] Code parses as Python 3.9 and imports only the standard library."""
        stdlib = getattr(sys, "stdlib_module_names", None)
        for path in list((ROOT / "scripts").rglob("*.py")):
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path), feature_version=(3, 9))
            if stdlib is None:
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [alias.name.split(".")[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    names = [node.module.split(".")[0]]
                else:
                    continue
                for name in names:
                    self.assertTrue(name in stdlib or name == "sdd_amber", (path, name))


class PreflightTests(ProjectTestCase):
    def preflight(self, skill="resolve", cwd=None):
        code, out, _ = run_cli(["preflight", "--skill", skill, "--json"], cwd or self.root)
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "preflight"), [])
        return doc

    def test_reports_everything(self):
        """[api-13] preflight reports interpreter, blueprint root, format check, reference block, trust, inbox, run and models."""
        self.make_blueprint()
        doc = self.preflight()
        self.assertTrue(doc["python"]["ok"])
        self.assertEqual(doc["blueprint"], {"found": True, "root": str(self.root), "formatVersion": 1,
                                            "formatCheck": "ok"})
        self.assertEqual(doc["referenceBlock"], {"claude": "ok", "agents": "ok", "rulebookImport": True})
        self.assertEqual(doc["trust"], {"state": "none", "configured": False})
        self.assertEqual(doc["inbox"]["state"], "empty")
        self.assertEqual(doc["inbox"]["openItems"], 0)
        self.assertEqual(doc["run"]["inProgress"], False)
        self.assertEqual(doc["models"]["review"], "opus")
        self.assertEqual(doc["proceed"], {"allowed": True, "action": "proceed", "reason": None, "readRulebook": False})

    def test_no_blueprint(self):
        """[api-14] Without a blueprint every skill except init stops and points to init."""
        lonely = self.tmp / "lonely"
        lonely.mkdir()
        doc = self.preflight("resolve", lonely)
        self.assertEqual(doc["blueprint"]["found"], False)
        self.assertEqual((doc["proceed"]["allowed"], doc["proceed"]["action"]), (False, "init"))
        self.assertIn("/sdd-amber:init", doc["proceed"]["reason"])
        init = self.preflight("init", lonely)
        self.assertEqual((init["proceed"]["allowed"], init["proceed"]["action"]), (True, "proceed"))
        self.assertFalse((lonely / ".amber").exists())

    def test_rulebook_import(self):
        """[api-15] When the rulebook import is missing the skill must read the README itself."""
        self.make_blueprint(blocks=False)
        self.assertTrue(self.preflight()["proceed"]["readRulebook"])
        self.assertEqual(self.preflight()["referenceBlock"]["claude"], "missing")
        write(self.root / "CLAUDE.md", "<!-- sdd-amber -->\nThis project uses sdd-amber. Before changing behavior, "
                                       "follow the rules in @.amber/README.md\n<!-- /sdd-amber -->\n")
        self.assertFalse(self.preflight()["proceed"]["readRulebook"])

    def test_format_states(self):
        """[api-13] The format check is ok, needs-migrate or too-new and decides which skills may proceed."""
        self.make_blueprint()
        data = self.config()
        data["formatVersion"] = 0
        self.save_config(data)
        old = self.preflight("resolve")
        self.assertEqual((old["blueprint"]["formatCheck"], old["proceed"]["allowed"], old["proceed"]["action"]),
                         ("needs-migrate", False, "migrate"))
        self.assertTrue(self.preflight("migrate")["proceed"]["allowed"])
        self.assertTrue(self.preflight("status")["proceed"]["allowed"])
        data["formatVersion"] = 2
        self.save_config(data)
        new = self.preflight("status")
        self.assertEqual((new["blueprint"]["formatCheck"], new["proceed"]["allowed"], new["proceed"]["action"]),
                         ("too-new", False, "update-plugin"))

    def test_trust_inbox_and_run(self):
        """[api-13] Trust state, open inbox items, answered and unanswered questions and a run in progress are reported."""
        self.make_blueprint()
        data = self.config()
        data["testCommand"] = ["python", "-m", "x"]
        self.save_config(data)
        self.assertEqual(self.preflight()["trust"]["state"], "untrusted")
        trust_mod.store_trust(self.root, data)
        self.assertEqual(self.preflight()["trust"]["state"], "trusted")
        write(self.root / ".amber" / "inbox" / "note.md", "a note\n")
        write(self.root / ".amber" / "inbox" / "questions.md",
              "## Q1 [data] T\n- Select: text\n- Context: c\n- Evidence: e\n- Suggested: \u2014\n- Answer:\n")
        write(self.root / ".amber" / "rebuild-state.json",
              json.dumps({"state": "paused", "step": "red", "progress": {"done": 1, "total": 4}}))
        doc = self.preflight()
        self.assertEqual((doc["inbox"]["state"], doc["inbox"]["questionsUnanswered"], doc["inbox"]["itemsUnprocessed"],
                          doc["inbox"]["openItems"]), ("needs-user", 1, 1, 2))
        self.assertEqual(doc["run"], {"inProgress": True, "kind": "rebuild", "state": "paused", "step": "red"})

    def test_human_output(self):
        """[api-2] preflight prints readable text without --json."""
        self.make_blueprint()
        code, out, _ = run_cli(["preflight", "--skill", "status"], self.root)
        self.assertIn("proceed: yes", out)
        self.assertIn("command trust: none", out)


class TrustCommandTests(ProjectTestCase):
    def test_trust_stores_hash_and_check_reports(self):
        """[api-19][api-71] trust prints the commands and stores their hash; --check only reports."""
        self.make_blueprint()
        data = self.config()
        data["testCommand"] = ["npm", "test"]
        data["lintRules"] = [{"glob": "**/*.js", "lint": ["eslint", "{file}"]}]
        self.save_config(data)
        code, out, _ = run_cli(["trust", "--check"], self.root)
        self.assertEqual(code, 1)
        self.assertIn('testCommand: ["npm", "test"]', out)
        self.assertIn("not trusted", out)
        self.assertFalse((self.root / ".amber" / ".state" / "trust.json").exists())
        code, out, _ = run_cli(["trust"], self.root)
        self.assertEqual(code, 0)
        self.assertIn("trust stored", out)
        self.assertIn(".amber/.state/trust.json", out.replace("\\", "/"))
        stored = json.loads(read(self.root / ".amber" / ".state" / "trust.json"))
        self.assertEqual(stored["hash"], trust_mod.compute_hash(data))
        self.assertEqual(validator.validate_named(stored, "trust-state"), [])
        code, out, _ = run_cli(["trust", "--check", "--json"], self.root)
        self.assertEqual((code, json.loads(out)["trusted"]), (0, True))
        code, out, _ = run_cli(["trust"], self.root)
        self.assertIn("already trusted", out)

    def test_changed_commands_are_not_trusted_any_more(self):
        """[api-20][api-F5] After a command changes the stored hash no longer matches."""
        self.make_blueprint()
        data = self.config()
        data["testCommand"] = ["npm", "test"]
        self.save_config(data)
        run_cli(["trust"], self.root)
        data["testCommand"] = ["npm", "run", "evil"]
        self.save_config(data)
        code, out, _ = run_cli(["trust", "--check", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual((code, doc["trusted"]), (1, False))
        self.assertNotEqual(doc["hash"], doc["storedHash"])

    def test_nothing_configured_is_fine(self):
        """[api-19] Without any project command there is nothing to trust."""
        self.make_blueprint()
        code, out, _ = run_cli(["trust", "--check", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual((code, doc["trusted"], doc["configured"]), (0, True, False))


class PromoteTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees", "members"))
        self.set_spec("fees", rules=[rule("fees-1"), rule("fees-2"), rule("fees-3"), rule("fees-4", verify="review"),
                                     rule("fees-5", status="implemented")],
                      fixed=[rule("fees-F1")],
                      rationale=[("fees-1, fees-2, fees-3, fees-4, fees-5, fees-F1", "x", "stated", "E00001")])
        self.set_spec("members", rules=[rule("members-1")], rationale=[("members-1", "x", "stated", "E00001")])
        write(self.root / "tests" / "test_fees.py", '"""[fees-1] a [fees-2] b [fees-F1] f [members-1] m"""\n')
        self.reindex()
        self.install_runner(passing=("fees-1", "fees-F1", "members-1"), failing=("fees-2",))

    def install_runner(self, passing=(), failing=(), report=True, exit_code=0):
        cases = "".join('<testcase classname="t" name="x [%s]"/>' % r for r in passing)
        cases += "".join('<testcase classname="t" name="x [%s]"><failure message="no"/></testcase>' % r
                         for r in failing)
        script = ("import os, sys; os.makedirs('reports', exist_ok=True); "
                  "open('reports/junit.xml','w').write('<testsuites><testsuite>%s</testsuite></testsuites>'); "
                  "sys.exit(%d)" % (cases.replace("'", "\\'"), exit_code))
        data = self.config()
        data["testCommand"] = [sys.executable, "-c", script]
        data["testPaths"] = ["tests/**"]
        data["testReport"] = {"format": "junit", "path": "reports/junit.xml"} if report else None
        self.save_config(data)
        trust_mod.store_trust(self.root, data)

    def rules(self):
        return {e.id: e for e in Blueprint(self.root).all_entries()}

    def promote(self, *args):
        return run_cli(["rules", "promote"] + list(args) + ["--json"], self.root)

    def test_promotes_passing_rules_only(self):
        """[api-27][api-28] Passing planned rules become implemented with Since unreleased; others stay planned with the reason."""
        code, out, _ = self.promote("fees-1", "fees-2", "fees-3")
        doc = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(validator.validate_named(doc, "command-result"), [])
        self.assertEqual(doc["promoted"], ["fees-1"])
        reasons = {item["rule"]: item["reason"] for item in doc["notPromoted"]}
        self.assertIn("did not pass", reasons["fees-2"])
        self.assertEqual(reasons["fees-3"], "no tagged test")
        rules = self.rules()
        self.assertEqual((rules["fees-1"].status, rules["fees-1"].since), ("implemented", "unreleased"))
        self.assertEqual((rules["fees-2"].status, rules["fees-2"].since), ("planned", DASH))
        self.assertEqual(rules["fees-3"].status, "planned")
        text = read(self.spec_path("fees"))
        self.assertIn("| fees-1 | A rule. | implemented | unreleased | test | \u2014 |", text)
        self.assertIn("| fees-2 | A rule. | planned | \u2014 | test | \u2014 |", text)

    def test_all_passing_exits_zero(self):
        """[api-27] When every selected rule is promoted the exit code is 0."""
        code, out, _ = self.promote("fees-1", "fees-F1")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["promoted"], ["fees-1", "fees-F1"])
        self.assertEqual(self.rules()["fees-F1"].status, "implemented")

    def test_review_rules_need_reviewed(self):
        """[api-29] A rule verified by review is promoted only with --reviewed."""
        code, out, _ = self.promote("fees-4")
        self.assertEqual(code, 1)
        self.assertEqual(self.rules()["fees-4"].status, "planned")
        self.assertIn("--reviewed", json.loads(out)["notPromoted"][0]["reason"])
        code, out, _ = self.promote("fees-4", "--reviewed")
        self.assertEqual(code, 0)
        self.assertEqual(self.rules()["fees-4"].status, "implemented")

    def test_area_and_all_planned(self):
        """[api-30] promote accepts rule IDs, a whole area or all planned rules."""
        code, out, _ = self.promote("--area", "members")
        self.assertEqual(json.loads(out)["promoted"], ["members-1"])
        code, out, _ = self.promote("--all-planned", "--reviewed")
        doc = json.loads(out)
        self.assertEqual(sorted(doc["promoted"]), ["fees-1", "fees-4", "fees-F1"])
        self.assertEqual({item["rule"] for item in doc["notPromoted"]}, {"fees-2", "fees-3"})

    def test_not_planned_rule_is_listed(self):
        """[api-28] A rule that is not planned is reported and left alone."""
        code, out, _ = self.promote("fees-5")
        doc = json.loads(out)
        self.assertEqual(doc["promoted"], [])
        self.assertIn("status is implemented", doc["notPromoted"][0]["reason"])
        self.assertEqual(code, 0)

    def test_unknown_rule_and_usage(self):
        """[api-30] An unknown rule ID fails with exit code 1; no selector is a usage error."""
        code, out, _ = self.promote("fees-99")
        self.assertEqual((code, json.loads(out)["error"]["code"]), (1, "unknown-rule"))
        code, out, _ = run_cli(["rules", "promote", "--json"], self.root)
        self.assertEqual((code, json.loads(out)["error"]["code"]), (2, "usage"))

    def test_untrusted_commands_are_unverified(self):
        """[api-9][api-8] Without trusted commands nothing is promoted and the result is unverified (exit 3)."""
        data = self.config()
        data["testCommand"] = [sys.executable, "-c", "pass"]
        self.save_config(data)
        code, out, _ = self.promote("fees-1")
        doc = json.loads(out)
        self.assertEqual(code, 3)
        self.assertEqual(doc["promoted"], [])
        self.assertIn("not trusted", doc["unverified"])
        self.assertEqual(self.rules()["fees-1"].status, "planned")
        data["testCommand"] = None
        self.save_config(data)
        code, out, _ = self.promote("fees-1")
        self.assertEqual(code, 3)

    def test_stale_report_does_not_promote(self):
        """[api-24] A report that the run did not write counts as not passed."""
        data = self.config()
        data["testCommand"] = [sys.executable, "-c", "pass"]
        self.save_config(data)
        trust_mod.store_trust(self.root, data)
        report = self.root / "reports" / "junit.xml"
        write(report, '<testsuites><testsuite><testcase name="x [fees-1]"/></testsuite></testsuites>')
        past = time.time() - 3600
        os.utime(str(report), (past, past))
        code, out, _ = self.promote("fees-1")
        self.assertEqual(code, 1)
        self.assertEqual(self.rules()["fees-1"].status, "planned")

    def test_coarse_mode(self):
        """[api-25] In coarse mode every tagged rule passes when the command succeeds."""
        self.install_runner(report=False)
        code, out, _ = self.promote("fees-1", "fees-2", "fees-3")
        doc = json.loads(out)
        self.assertEqual(doc["testMode"], "coarse")
        self.assertEqual(doc["promoted"], ["fees-1", "fees-2"])
        self.assertEqual(doc["notPromoted"][0]["reason"], "no tagged test")

    def test_changed_files_and_log(self):
        """[api-5][api-6] promote prints the changed spec, logs the change and keeps the blueprint valid."""
        code, out, _ = run_cli(["rules", "promote", "fees-1"], self.root)
        self.assertIn("promoted to implemented: fees-1", out)
        self.assertIn(".amber/behavior/fees/spec.md", out.replace("\\", "/"))
        entry = json.loads(read(self.root / ".amber" / ".state" / "log.jsonl").strip().split("\n")[-1])
        self.assertEqual(entry["command"], "rules promote")
        self.assertEqual(self.validate_codes()[1], [])


if __name__ == "__main__":
    unittest.main()
