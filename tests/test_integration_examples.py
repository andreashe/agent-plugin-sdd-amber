"""Integration docs: every script in examples/integration runs against a copy of examples/club-manager and
produces the documented output (POSIX sh + jq and Python variants), and the pages are consistent."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from helpers import ROOT  # noqa: E402

from sdd_amber.machine import validator  # noqa: E402

DOCS = ROOT / "docs" / "integration"
EXAMPLES = ROOT / "examples" / "integration"
EXAMPLE_PROJECT = ROOT / "examples" / "club-manager"
GENERATED = ("__pycache__", ".state", "reports", "status.json", "progress.json")


def _python_command():
    exe = Path(sys.executable).as_posix()
    if " " not in exe:
        return exe
    return shutil.which("python3") or shutil.which("python") or "python"


def _find_bash():
    candidates = ["C:/Program Files/Git/bin/bash.exe", "C:/Program Files/Git/usr/bin/bash.exe"]
    found = [c for c in candidates if os.path.exists(c)] + [shutil.which("bash")]
    for bash in found:
        if not bash:
            continue
        try:
            done = subprocess.run([bash, "-c", "command -v jq >/dev/null && echo ok"], capture_output=True, text=True,
                                  timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.stdout.strip() == "ok":
            return bash
    return None


BASH = _find_bash()
AMBER = _python_command() + " -m sdd_amber"


def _env(**extra):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "scripts")
    env["SDD_AMBER"] = AMBER
    env["PYTHONIOENCODING"] = "utf-8"
    env.update(extra)
    return env


class Fixture:
    """A fresh copy of the example project in a temporary folder."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="integ-"))
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        self.project = self.tmp / "club"
        shutil.copytree(str(EXAMPLE_PROJECT), str(self.project), ignore=shutil.ignore_patterns(*GENERATED))

    def cli(self, *args):
        cmd = AMBER.split() + ["-C", str(self.project)] + list(args)
        done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=_env())
        return done.returncode, done.stdout

    def cli_json(self, *args):
        code, out = self.cli(*args, "--json")
        return code, json.loads(out)

    def script(self, name, *args, **env):
        raise NotImplementedError

    def set_rules_implemented(self, *rule_ids):
        """Pretend that rules were built, so that a feature counts as done."""
        spec = self.project / ".amber" / "behavior" / "fees" / "spec.md"
        text = spec.read_text(encoding="utf-8")
        for rule_id in rule_ids:
            text = re.sub(r"(\| %s \|[^\n]*?\|) planned \| \u2014 \|" % re.escape(rule_id),
                          r"\1 implemented | unreleased |", text)
        spec.write_text(text, encoding="utf-8", newline="\n")


class Scenarios(Fixture):
    """The recipes; subclasses decide how a script is started."""

    def test_poll_stops_for_a_human(self):
        """[api-76] The polling loop stops with exit 10 when the next action needs a person."""
        code, out = self.script("poll-next-action", str(self.project), "--max-iterations", "3", "--interval", "0")
        self.assertEqual(code, 10, out)
        self.assertIn("[1] nextAction=answer-questions: a human is needed: Answer the open questions", out)

    def test_poll_dry_run_names_the_headless_command(self):
        """[api-76] After the questions are answered, the loop would start /sdd-amber:resolve headless."""
        self.cli("inbox", "answer", "Q1", "--select", "b", "Q3", "--text", "x")
        code, out = self.script("poll-next-action", str(self.project), "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("[1] nextAction=run-resolve: would run: claude -p /sdd-amber:resolve --output-format json "
                      "--permission-mode dontAsk --allowedTools 'Bash(sdd-amber *),Edit,Write,Read,Glob,Grep,Agent'",
                      out)

    def test_poll_runs_the_skill_and_reads_last_run(self):
        """[api-16] The loop starts the skill headless, checks is_error and reads the last-run file."""
        self.cli("inbox", "answer", "Q1", "--select", "b", "Q3", "--text", "x")
        fake = self.tmp / "fake_claude.py"
        fake.write_text(
            "import json, os, subprocess, sys\n"
            "assert '--bare' not in sys.argv and sys.argv[1] == '-p', sys.argv\n"
            "assert os.environ['CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS'] == '0'\n"
            "skill = sys.argv[2].split(':')[-1]\n"
            "subprocess.run([%r, '-m', 'sdd_amber', 'last-run', '--skill', skill, '--result', 'ok',\n"
            "                '--summary', 'fake run'], check=True, capture_output=True)\n"
            "print(json.dumps({'type': 'result', 'is_error': False, 'result': 'done'}))\n" % _python_command(),
            encoding="utf-8")
        code, out = self.script("poll-next-action", str(self.project), "--max-iterations", "2", "--interval", "0",
                                CLAUDE="%s %s" % (_python_command(), fake.as_posix()))
        self.assertEqual(code, 3, out)
        self.assertIn("[1] nextAction=run-resolve: running /sdd-amber:resolve", out)
        self.assertIn("[1] resolve finished: ok - fake run", out)
        self.assertIn("iteration limit reached", out)

    def test_poll_reports_a_failed_headless_run(self):
        """[api-12] A headless run with is_error true stops the loop with exit 1."""
        self.cli("inbox", "answer", "Q1", "--select", "b", "Q3", "--text", "x")
        fake = self.tmp / "failing_claude.py"
        fake.write_text("import json\nprint(json.dumps({'is_error': True, 'result': 'not logged in'}))\n",
                        encoding="utf-8")
        code, out = self.script("poll-next-action", str(self.project), "--interval", "0",
                                CLAUDE="%s %s" % (_python_command(), fake.as_posix()))
        self.assertEqual(code, 1, out)
        self.assertIn("the headless run failed: not logged in", out)

    def test_submit_a_wish_and_follow_it(self):
        """[api-47] A wish enters through inbox add (source = calling system); following shows it is not yet a feature."""
        code, out = self.script("submit-wish", str(self.project), "Send a birthday greeting to members.",
                                "--areas", "members")
        self.assertEqual(code, 0, out)
        match = re.search(r"^submitted file:\.amber/inbox/(ticketsystem-\d{4}-\d\d-\d\d-1\.md)$", out, re.M)
        self.assertTrue(match, out)
        name = match.group(1)
        self.assertIn("note " + name, out)
        text = (self.project / ".amber" / "inbox" / name).read_text(encoding="utf-8")
        self.assertIn("Send a birthday greeting", text)
        self.assertIn("ticketsystem", text)
        code, status = self.cli_json("inbox", "status")
        self.assertEqual(status["counts"]["itemsUnprocessed"], 2)
        code, out = self.script("follow-feature", str(self.project), "--note", name, "--max-polls", "2",
                                "--interval", "0")
        self.assertEqual(code, 3, out)
        self.assertEqual(out.count("not processed yet: " + name), 2, out)

    def test_follow_a_feature_until_done(self):
        """[api-44] The audit index shows requirement statuses; the follower ends with exit 0 once the feature is done."""
        code, out = self.script("follow-feature", str(self.project), "--event", "E00002", "--max-polls", "2",
                                "--interval", "0")
        self.assertEqual(code, 3, out)
        self.assertIn('poll 1/2: E00002 "Family discount" status=partial requirements: R1 planned, R2 done, R3 planned',
                      out)
        self.set_rules_implemented("fees-7", "fees-8")
        code, out = self.script("follow-feature", str(self.project), "--event", "E00002", "--max-polls", "2",
                                "--interval", "0")
        self.assertEqual(code, 0, out)
        self.assertIn('poll 1/2: E00002 "Family discount" status=done requirements: R1 done, R2 done, R3 done', out)

    def test_questions_are_listed_and_answered_incl_multi_select(self):
        """[api-11] Open questions are listed (exit 10) and answers, also multi-select, are written with inbox answer."""
        code, out = self.script("answer-questions", str(self.project))
        self.assertEqual(code, 10, out)
        self.assertIn("Q1 [events] one: Should a member be told when they move up from the waiting list?", out)
        self.assertIn("   b) a line is printed by the cancel command (suggested)", out)
        self.assertIn("Q3 [members] text: Which address parts should be stored separately?", out)
        self.assertNotIn("Q2 [fees]", out)
        code, out = self.script("answer-questions", str(self.project), "--all")
        self.assertIn("Q2 [fees] many: Which exports besides format XYZ should the club have?", out)
        self.assertIn('   answer: {"keys":["a"]}', out)
        answers = EXAMPLES / "answers-resolve.example.json"
        code, out = self.script("answer-questions", str(self.project), "--answers", str(answers))
        self.assertEqual(code, 0, out)
        self.assertIn("answered 3 question(s)", out)
        self.assertIn("state=needs-resolve unanswered=0", out)
        code, status = self.cli_json("inbox", "status")
        by_id = {q["id"]: q for q in status["questions"]}
        self.assertEqual(by_id["Q2"]["answer"], {"keys": ["a", "b"]})
        self.assertEqual(by_id["Q1"]["answer"], {"keys": ["b"]})
        self.assertEqual(by_id["Q3"]["answer"], {"text": "Street, number, postcode and city as separate fields"})

    def test_an_invalid_answer_is_refused(self):
        """[api-12] An unknown option key is refused with exit 1 and the message of the error document."""
        bad = self.tmp / "bad.json"
        bad.write_text(json.dumps({"schema": "sdd-amber/answers-resolve", "schemaVersion": 1,
                                   "answers": [{"question": "Q1", "keys": ["z"]}]}), encoding="utf-8")
        code, out = self.script("answer-questions", str(self.project), "--answers", str(bad))
        self.assertEqual(code, 1, out)
        self.assertIn("refused: Q1: unknown option key z (options: a, b, c)", out)

    def test_dashboard_mirror_follows_the_change_log(self):
        """[api-46] The mirror exports once, sees nothing new, and re-exports after a change appears in log.jsonl."""
        out_dir = self.tmp / "mirror"
        code, out = self.script("dashboard-mirror", str(self.project), str(out_dir))
        self.assertEqual(code, 0, out)
        self.assertIn("exported rules=45 decisions=13 events=2 questions=3", out)
        exported = json.loads((out_dir / "export.json").read_text(encoding="utf-8"))
        self.assertEqual(validator.validate_named(exported, "export"), [])
        code, out = self.script("dashboard-mirror", str(self.project), str(out_dir))
        self.assertIn("poll 1: no change", out)
        self.cli("inbox", "add", "--text", "A new wish.")
        code, out = self.script("dashboard-mirror", str(self.project), str(out_dir))
        self.assertIn("poll 1: 1 new log line(s)", out)
        self.assertIn("change: inbox add file:.amber/inbox/external-", out)
        self.assertIn("exported rules=45", out)

    def test_ci_gate(self):
        """[api-8] The gate fails with 4 while a feature is open, passes when all are done and fails with 1 on errors."""
        code, out = self.script("ci-gate", str(self.project))
        self.assertEqual(code, 4, out)
        self.assertIn("validate: pass (0 errors, 1 warnings)", out)
        self.assertIn('features: 1 not done\n  E00002 "Family discount" (partial)', out.replace("\r", ""))
        self.set_rules_implemented("fees-7", "fees-8")
        code, out = self.script("ci-gate", str(self.project))
        self.assertEqual(code, 0, out)
        self.assertIn("features: all done", out)
        spec = self.project / ".amber" / "behavior" / "fees" / "spec.md"
        spec.write_text(spec.read_text(encoding="utf-8").replace("D00006", "D99999", 1), encoding="utf-8",
                        newline="\n")
        code, out = self.script("ci-gate", str(self.project))
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"validate: fail \(\d+ errors")
        self.assertIn("  error ", out)

    def test_rebuild_from_json_prepares_the_new_project(self):
        """[api-17] [api-F14] Export, copy and import; the old project only gets the export folder."""
        target = self.tmp / "club-v2"
        code, out = self.script("rebuild-from-json", str(self.project), str(target),
                                str(EXAMPLES / "answers-rebuild-import.example.json"))
        self.assertEqual(code, 0, out)
        self.assertIn("exported: .amber/rebuild/export", out)
        self.assertRegex(out, r"imported: 41 rules to build, free layers: tech")
        self.assertIn('claude -p "/sdd-amber:rebuild"', out)
        self.assertFalse((self.project / ".amber" / "rebuild.md").exists())
        self.assertIn("layers/tech:       free", (target / ".amber" / "rebuild.md").read_text(encoding="utf-8"))
        self.assertTrue((target / ".amber" / "rebuild-state.json").exists())
        # a second import would replace rules, so it is refused
        code, out = self.script("rebuild-from-json", str(self.project), str(target))
        self.assertEqual(code, 1, out)
        self.assertIn("refused: this project already has a blueprint", out)

    def test_rebuild_from_json_refuses_an_unknown_aspect(self):
        """[api-12] Answers the CLI rejects end with exit 1 and its message."""
        bad = self.tmp / "bad-answers.json"
        bad.write_text(json.dumps({"schema": "sdd-amber/answers-rebuild-import", "schemaVersion": 1,
                                   "change": {"colour": "blue"}}), encoding="utf-8")
        code, out = self.script("rebuild-from-json", str(self.project), str(self.tmp / "club-v2"), str(bad))
        self.assertEqual(code, 1, out)
        self.assertIn("refused: unknown aspect colour", out)
        self.assertFalse((self.tmp / "club-v2" / ".amber" / "rebuild.md").exists())

    def test_progress_monitor(self):
        """[api-60] The monitor prints one line and alarms on paused, blocked and stalled runs (fixtures)."""
        fixtures = EXAMPLES / "fixtures"
        running = str(fixtures / "progress-running.json")
        code, out = self.script("progress-monitor", running, "--now", "2026-12-21T10:00:00+01:00")
        self.assertEqual(code, 0, out)
        self.assertEqual(out.strip(), "implement running 55% phase=green area=area:fees steps 5/9 rules 1/3 "
                         "estimate 1150s finish 2026-12-21T10:00:22+01:00 (low confidence)")
        code, out = self.script("progress-monitor", running, "--now", "2026-12-21T11:30:00+01:00")
        self.assertEqual(code, 22, out)
        self.assertIn("ALARM stalled: no update for 6528 s (limit 1388 s)", out)
        code, out = self.script("progress-monitor", running, "--now", "2026-12-21T08:50:00Z")
        self.assertEqual(code, 0, out)
        code, out = self.script("progress-monitor", str(fixtures / "progress-paused.json"))
        self.assertEqual(code, 20, out)
        self.assertIn("ALARM paused: stopped without progress", out)
        code, out = self.script("progress-monitor", str(fixtures / "progress-blocked.json"))
        self.assertEqual(code, 21, out)
        self.assertIn("ALARM blocked: area:fees: 3 attempts failed in green", out)
        code, out = self.script("progress-monitor", str(fixtures / "progress-done.json"))
        self.assertEqual(code, 0, out)
        self.assertIn("implement done 100%", out)
        code, out = self.script("progress-monitor", str(self.project))
        self.assertEqual(code, 2, out)
        self.assertIn("no progress file", out)

    def test_progress_monitor_reads_a_real_progress_file(self):
        """[api-60] The monitor reads the progress.json that a real rebuild run writes (paused by hand)."""
        target = self.tmp / "club-v2"
        code, out = self.script("rebuild-from-json", str(self.project), str(target),
                                str(EXAMPLES / "answers-rebuild-import.example.json"))
        self.assertEqual(code, 0, out)
        env = _env()
        for args in (["rebuild", "next", "--json"], ["rebuild", "pause", "--json"]):
            done = subprocess.run(AMBER.split() + ["-C", str(target)] + args, capture_output=True, text=True,
                                  encoding="utf-8", env=env)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        code, out = self.script("progress-monitor", str(target))
        self.assertEqual(code, 20, out)
        self.assertIn("rebuild paused 4% phase=setup area=- steps 1/25 rules 0/41 estimate none", out)
        self.assertIn("ALARM paused: paused by the user", out)


class PythonExamples(Scenarios, unittest.TestCase):
    def script(self, name, *args, **env):
        cmd = [sys.executable, str(EXAMPLES / (name + ".py"))] + list(args)
        done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=_env(**env))
        return done.returncode, (done.stdout + done.stderr).replace("\r\n", "\n")


@unittest.skipUnless(BASH, "bash with jq is not available")
class ShellExamples(Scenarios, unittest.TestCase):
    def script(self, name, *args, **env):
        path = (EXAMPLES / (name + ".sh")).as_posix()
        done = subprocess.run([BASH, path] + [str(a) for a in args], capture_output=True, text=True,
                              encoding="utf-8", env=_env(**env))
        return done.returncode, (done.stdout + done.stderr).replace("\r\n", "\n")


class RequirementCoverageTests(Fixture, unittest.TestCase):
    """The commands of requirement-coverage.md print what the page shows."""

    def blocks(self, language):
        text = (DOCS / "requirement-coverage.md").read_text(encoding="utf-8")
        return re.findall(r"```%s\n(.*?)```" % language, text, re.S)

    def shell(self, script):
        # the page calls the plain command `sdd-amber`; here it is the program under test
        done = subprocess.run([BASH, "-c", 'sdd-amber() { $SDD_AMBER "$@"; }\n' + script], cwd=str(self.project),
                              capture_output=True, text=True, encoding="utf-8", env=_env())
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.replace("\r", "").splitlines()

    @unittest.skipUnless(BASH, "needs bash and jq")
    def test_commands_print_the_documented_output(self):
        """[docs-19] The commands of the coverage page produce exactly the output shown there."""
        scripts, outputs = self.blocks("sh"), self.blocks("text")
        self.assertEqual(self.shell(scripts[0]), outputs[0].splitlines())
        self.assertEqual(self.shell(scripts[1]), outputs[1].splitlines())

    @unittest.skipUnless(BASH, "needs bash and jq")
    def test_a_rule_without_a_passing_test_is_not_proven(self):
        """[docs-19] A built rule without a test, with a failing test or without a test run is never shown as proven."""
        script = self.blocks("sh")[1]
        self.set_rules_implemented("fees-7", "fees-8")
        tests = self.project / "tests" / "test_fees.py"
        source = tests.read_text(encoding="utf-8")
        tests.write_text(source + '\n\nclass Broken(unittest.TestCase):\n    def test_family(self):\n'
                         '        """[fees-7] Family discount."""\n        self.fail("not there")\n',
                         encoding="utf-8", newline="\n")
        proof = {line.split("\t")[2]: line.split("\t")[4] for line in self.shell(script)}
        self.assertEqual(proof, {"fees-7": "failing", "fees-8": "no test", "members-4": "proven"})
        settings = self.project / ".amber" / "amber.json"
        config = json.loads(settings.read_text(encoding="utf-8"))
        config["testCommand"] = None
        settings.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="\n")
        proof = {line.split("\t")[2]: line.split("\t")[4] for line in self.shell(script)}
        self.assertEqual(proof, {"fees-7": "unverified", "fees-8": "no test", "members-4": "unverified"})


class FilePageTests(Fixture, unittest.TestCase):
    """The commands of the pages in files/ print what the pages show."""

    def run_page(self, name, cwd):
        """Run every sh or python block that is followed by a text block and compare the two."""
        text = (DOCS / "files" / (name + ".md")).read_text(encoding="utf-8")
        pairs = re.findall(r"(?:<!-- fixture: ([a-z-]+) -->\n)?```(sh|python)\n((?:(?!```).)*?)\n```\n\n"
                           r"```text\n(.*?)\n?```", text, re.S)
        self.assertTrue(pairs, name)
        for fixture, language, code, expected in pairs:
            if name == "progress":  # a comment above a block names another progress file
                shutil.copy(str(EXAMPLES / "fixtures" / ((fixture or "progress-running") + ".json")),
                            str(cwd / ".amber" / "progress.json"))
            if language == "sh":
                if not BASH:
                    continue
                cmd = [BASH, "-c", code]
            else:
                cmd = [sys.executable, "-c", code]
            done = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", env=_env())
            self.assertEqual(done.returncode, 0, "%s: %s" % (name, done.stderr))
            self.assertEqual(done.stdout.replace("\r", "").splitlines(), expected.splitlines(), "%s: %s" % (name, code))

    def test_pages_of_the_project_files(self):
        """[docs-23] The pages about status, inbox, audit index, last run and change log show real output."""
        self.cli("status", "--write")
        self.cli("inbox", "status", "--write")
        self.cli("index")
        self.cli("last-run", "--skill", "resolve", "--result", "ok", "--summary", "Created E00003",
                 "--changed", "event:E00003")
        for name in ("status", "inbox-status", "audit-index", "last-run"):
            self.run_page(name, self.project)
        self.cli("inbox", "add", "--source", "ticketsystem", "--text", "A new wish.")
        self.cli("inbox", "answer", "Q1", "--select", "b")
        self.run_page("change-log", self.project)

    def test_progress_page(self):
        """[docs-23] The commands of the progress page read a progress file of a running implement run."""
        self.run_page("progress", self.project)

    def test_run_state_page(self):
        """[docs-23] The command of the run state page reads the state of a paused rebuild."""
        target = self.tmp / "club-v2"
        script = [sys.executable, str(EXAMPLES / "rebuild-from-json.py"), str(self.project), str(target),
                  str(EXAMPLES / "answers-rebuild-import.example.json")]
        done = subprocess.run(script, capture_output=True, text=True, encoding="utf-8", env=_env())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        for args in (["rebuild", "next"], ["rebuild", "pause"]):
            subprocess.run(AMBER.split() + ["-C", str(target)] + args, check=True, capture_output=True, env=_env())
        self.run_page("run-state", target)


class ReadmeTests(unittest.TestCase):
    def check_quick_start(self, title):
        """The section has a left-to-right diagram that names the skills of its commands by their short names."""
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        section = text.split("## Quick start: %s\n" % title, 1)[1].split("\n## ", 1)[0]
        diagram = re.search(r"```mermaid\nflowchart LR\n(.*?)```", section, re.S)
        self.assertIsNotNone(diagram, title)
        skills = set(re.findall(r"/sdd-amber:([a-z-]+)", section))
        self.assertTrue(skills)
        nodes = set(re.findall(r'\["([a-z-]+)(?:<br/>[^"]*)?"\]', diagram.group(1)))
        self.assertLessEqual(skills, nodes, title)

    def test_quick_starts_have_a_horizontal_diagram(self):
        """[docs-18] The quick starts for a new and an existing project have a left-to-right Mermaid diagram."""
        self.check_quick_start("new project")
        self.check_quick_start("existing project")

    def test_rebuild_quick_start_has_a_horizontal_diagram(self):
        """[docs-20] The quick start for a rebuild has a left-to-right Mermaid diagram."""
        self.check_quick_start("rebuild with another technology")

    def test_diagrams_use_short_skill_names(self):
        """[docs-20] No Mermaid diagram of the documentation uses the prefix /sdd-amber:."""
        for path in [ROOT / "README.md"] + sorted((ROOT / "docs").rglob("*.md")):
            for block in re.findall(r"```mermaid\n(.*?)```", path.read_text(encoding="utf-8"), re.S):
                self.assertNotIn("/sdd-amber:", block, path.name)


class PagesTests(unittest.TestCase):
    PAGES = ["index", "overview", "files", "references", "cli", "headless-skills", "recipes", "schemas",
             "troubleshooting", "requirement-coverage"]

    def read(self, name):
        return (DOCS / (name + ".md")).read_text(encoding="utf-8")

    def test_all_pages_exist(self):
        """[api-38] Every page the documentation plan names exists and is linked from index.md."""
        index = self.read("index")
        for page in self.PAGES:
            self.assertTrue((DOCS / (page + ".md")).exists(), page)
            if page != "index":
                self.assertIn("(%s.md" % page, index, page)

    def test_relative_links_resolve(self):
        """[api-38] Every relative Markdown link in docs/integration resolves to a file."""
        for path in DOCS.rglob("*.md"):
            for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", path.read_text(encoding="utf-8")):
                if re.match(r"[a-z]+:", target):
                    continue
                self.assertTrue((path.parent / target).exists(), "%s links to missing %s" % (path.name, target))

    def test_json_blocks_validate_against_their_schema(self):
        """[api-39] Every complete JSON block with a sdd-amber schema name in the pages validates."""
        checked = 0
        for path in list(DOCS.glob("*.md")) + list((DOCS / "files").glob("*.md")):
            for block in re.findall(r"```json\n(.*?)```", path.read_text(encoding="utf-8"), re.S):
                try:
                    doc = json.loads(block)
                except ValueError:
                    continue
                name = doc.get("schema", "") if isinstance(doc, dict) else ""
                if not name.startswith("sdd-amber/"):
                    continue
                schema = name.split("/", 1)[1]
                if not (ROOT / "templates" / "schemas" / (schema + ".schema.json")).exists():
                    continue
                self.assertEqual(validator.validate_named(doc, schema), [], "%s: %s" % (path.name, schema))
                checked += 1
        self.assertGreater(checked, 8)

    def test_every_schema_is_listed(self):
        """[api-39] schemas.md lists every shipped schema file."""
        text = self.read("schemas")
        for path in sorted((ROOT / "templates" / "schemas").glob("*.schema.json")):
            self.assertIn("`%s`" % path.name[:-len(".schema.json")], text, path.name)

    def test_every_example_is_used_in_the_recipes(self):
        """[api-44] Every script is named in recipes.md, in both variants, and the key output lines match the tests."""
        text = self.read("recipes")
        scripts = sorted({p.stem for p in EXAMPLES.glob("*.sh")})
        self.assertGreaterEqual(len(scripts), 8)
        for name in scripts:
            self.assertTrue((EXAMPLES / (name + ".py")).exists(), name)
            self.assertIn(name + ".sh", text, name)
            self.assertIn(name + ".py", text, name)
        for line in ('E00002 "Family discount" status=partial requirements: R1 planned, R2 done, R3 planned',
                     "exported rules=45 decisions=13 events=2 questions=3",
                     "ALARM stalled: no update for 6528 s (limit 1388 s)",
                     "implement running 55% phase=green area=area:fees steps 5/9 rules 1/3",
                     "validate: pass (0 errors, 1 warnings)"):
            self.assertIn(line, text, line)

    def test_progress_fixtures_match_the_schema(self):
        """[api-60] The progress fixtures validate against the progress schema."""
        for path in sorted((EXAMPLES / "fixtures").glob("progress-*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(validator.validate_named(doc, "progress"), [], path.name)

    def test_answers_example_matches_the_schema(self):
        """[api-17] The answers example and the rebuild config validate against their schemas."""
        doc = json.loads((EXAMPLES / "answers-resolve.example.json").read_text(encoding="utf-8"))
        self.assertEqual(validator.validate_named(doc, "answers-resolve"), [])
        doc = json.loads((EXAMPLES / "answers-rebuild-import.example.json").read_text(encoding="utf-8"))
        self.assertEqual(validator.validate_named(doc, "answers-rebuild-import"), [])
        doc = json.loads((EXAMPLES / "rebuild-config.json").read_text(encoding="utf-8"))
        self.assertEqual(validator.validate_named(doc, "rebuild-config"), [])


class UserPageTests(unittest.TestCase):
    def page(self, name):
        return (ROOT / "docs" / "user" / name).read_text(encoding="utf-8")

    def test_troubleshooting_topics(self):
        """[docs-21] The troubleshooting page covers Git Bash, missing Python, a blocked rebuild and hook switches."""
        text = self.page("troubleshooting.md")
        for topic in ("Git Bash", "## Python not found", "## The rebuild is blocked", "hooks."):
            self.assertIn(topic, text)

    def test_configuration_topics(self):
        """[docs-22] The configuration page covers the permission rule, who may change commands, reports, models, retention."""
        text = self.page("configuration.md")
        for topic in ("Bash(sdd-amber *)", "## Who may change amber.json", "## Test reports", "## Models and cost",
                      "cleanupPeriodDays"):
            self.assertIn(topic, text)


if __name__ == "__main__":
    unittest.main()
