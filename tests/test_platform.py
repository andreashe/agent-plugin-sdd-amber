"""Platform helpers: atomic writes, paths, globs, process execution, trust, JUnit and test evaluation."""
import os
import sys
import time
import unittest
from pathlib import Path

from helpers import ProjectTestCase, write

from sdd_amber.platform import fsio, globbing, junit, paths, procs, testresults, trust


class FileWriteTests(ProjectTestCase):
    def test_atomic_utf8_write(self):
        """[api-4] Files are written atomically as UTF-8, new files with LF, and no temp file stays behind."""
        target = self.tmp / "sub dir" / "\u00e4.md"
        fsio.atomic_write_text(target, "gr\u00fc\u00dfe\nzwei\n")
        self.assertEqual(target.read_bytes(), "gr\u00fc\u00dfe\nzwei\n".encode("utf-8"))
        self.assertEqual([p.name for p in target.parent.iterdir()], ["\u00e4.md"])

    def test_keeps_crlf(self):
        """[api-4] Rewriting a CRLF file keeps its line-ending style."""
        target = self.tmp / "crlf.md"
        write(target, "one\ntwo\n", "\r\n")
        text, newline = fsio.read_text(target)
        self.assertEqual((text, newline), ("one\ntwo\n", "\r\n"))
        fsio.atomic_write_text(target, "one\ntwo\nthree\n")
        self.assertEqual(target.read_bytes(), b"one\r\ntwo\r\nthree\r\n")
        lf = self.tmp / "lf.md"
        write(lf, "a\nb\n")
        fsio.atomic_write_text(lf, "a\nb\nc\n")
        self.assertEqual(lf.read_bytes(), b"a\nb\nc\n")

    def test_failed_write_keeps_original(self):
        """[api-4] A write that fails leaves the original file untouched."""
        target = self.tmp / "keep.md"
        write(target, "original\n")
        with self.assertRaises(UnicodeEncodeError):
            fsio.atomic_write_text(target, "bad \ud800 surrogate")
        self.assertEqual(target.read_text(encoding="utf-8"), "original\n")
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name.startswith(".tmp")], [])


class PathAndGlobTests(unittest.TestCase):
    def test_normalize(self):
        """[data-62] Paths use forward slashes, Windows backslashes and Git Bash drive forms are normalised."""
        self.assertEqual(paths.normalize("src\\fees\\calc.py"), "src/fees/calc.py")
        self.assertEqual(paths.normalize("C:\\Users\\me\\proj\\..\\x", windows=True), "C:/Users/me/x")
        self.assertEqual(paths.normalize("/c/Users/me", windows=True), "C:/Users/me")
        self.assertEqual(paths.normalize("a//b/./c/"), "a/b/c")
        self.assertTrue(paths.is_absolute("C:\\x"))
        self.assertTrue(paths.is_absolute("/x"))
        self.assertFalse(paths.is_absolute("x\\y"))

    def test_relative_to(self):
        """[api-52] A Windows-style absolute path is made relative to the project root, ignoring drive case."""
        self.assertEqual(paths.relative_to("C:\\work\\proj", "c:\\work\\proj\\src\\a.py", windows=True), "src/a.py")
        self.assertEqual(paths.relative_to("C:/work/proj", "C:/work/other/a.py", windows=True), None)
        self.assertEqual(paths.relative_to("/work/proj", "/work/proj/a b/\u00e4.py", windows=False), "a b/\u00e4.py")
        self.assertEqual(paths.relative_to("/work/proj", "/work/proj", windows=False), "")
        self.assertIsNone(paths.relative_to("/work/proj", "/work/project/a.py", windows=False))

    def test_glob_syntax(self):
        """[data-62] Glob syntax supports *, **, ? and {a,b}."""
        self.assertTrue(globbing.match("src/*.py", "src/a.py"))
        self.assertFalse(globbing.match("src/*.py", "src/sub/a.py"))
        self.assertTrue(globbing.match("src/**", "src/a/b/c.py"))
        self.assertTrue(globbing.match("src/**/x.py", "src/x.py"))
        self.assertTrue(globbing.match("src/**/x.py", "src/a/b/x.py"))
        self.assertTrue(globbing.match("**/*.py", "x.py"))
        self.assertTrue(globbing.match("**/*.py", "a/b/x.py"))
        self.assertTrue(globbing.match("f?.py", "f1.py"))
        self.assertFalse(globbing.match("f?.py", "f12.py"))
        self.assertTrue(globbing.match("**/*.{ts,tsx,js}", "a/b.tsx"))
        self.assertFalse(globbing.match("**/*.{ts,tsx,js}", "a/b.py"))
        self.assertTrue(globbing.match("tests/**", "tests/test \u00e4.py"))
        self.assertTrue(globbing.match("src/**", "src\\a\\b.py"))
        self.assertTrue(globbing.match("src/a.b", "src/a.b"))
        self.assertFalse(globbing.match("src/a.b", "src/aXb"))
        self.assertTrue(globbing.match_any(["x/**", "y/**"], "y/z"))


class ProcessTests(ProjectTestCase):
    def test_no_shell(self):
        """[integrations-28] Commands start without a shell: arguments reach the program unchanged."""
        tricky = "a b & echo injected; $HOME \"q\" \u00e4"
        result = procs.run_command([sys.executable, "-c", "import sys; print(sys.argv[1])", tricky], cwd=str(self.root),
                                   env={"PYTHONUTF8": "1"})
        self.assertTrue(result.ok)
        self.assertEqual(result.stdout.strip(), tricky)

    def test_working_directory_and_exit_code(self):
        """[api-21] The command runs with the given working directory and its exit code is reported."""
        result = procs.run_command([sys.executable, "-c", "import os, sys; print(os.getcwd()); sys.exit(3)"],
                                   cwd=str(self.root), env={"PYTHONUTF8": "1"})
        self.assertEqual(result.exit_code, 3)
        self.assertEqual(os.path.realpath(result.stdout.strip()), os.path.realpath(str(self.root)))

    def test_timeout(self):
        """[api-21] A command that exceeds the time limit is killed and reported as timed out."""
        started = time.time()
        result = procs.run_command([sys.executable, "-c", "import time; time.sleep(30)"], timeout=1)
        self.assertTrue(result.timed_out)
        self.assertIsNone(result.exit_code)
        self.assertLess(time.time() - started, 20)

    def test_missing_executable(self):
        """[integrations-28] A missing program is reported, not raised."""
        result = procs.run_command(["no-such-program-xyz"], cwd=str(self.root))
        self.assertFalse(result.ok)
        self.assertIn("not found", result.error)

    @unittest.skipUnless(os.name == "nt", "needs Windows .cmd handling")
    def test_cmd_file_resolution(self):
        """[integrations-28] On Windows the executable search finds .cmd and .bat files."""
        bin_dir = self.tmp / "bin dir"
        write(bin_dir / "mytool.cmd", "@echo off\r\necho cmd-ok %1\r\n")
        write(bin_dir / "other.bat", "@echo off\r\necho bat-ok\r\n")
        env = {"PATH": str(bin_dir) + os.pathsep + os.environ.get("PATH", "")}
        first = procs.run_command(["mytool", "x"], cwd=str(self.root), env=env)
        self.assertEqual(first.stdout.strip(), "cmd-ok x")
        second = procs.run_command(["other"], cwd=str(self.root), env=env)
        self.assertEqual(second.stdout.strip(), "bat-ok")


class TrustTests(ProjectTestCase):
    def test_hash_is_canonical(self):
        """[api-18] The trust hash covers the canonical JSON of the five command keys only."""
        first = {"testCommand": ["npm", "test"], "lintRules": [{"glob": "*.py", "lint": ["ruff", "{file}"]}]}
        reordered = {"lintRules": [{"lint": ["ruff", "{file}"], "glob": "*.py"}], "testCommand": ["npm", "test"],
                     "projectVersion": "9.9.9", "lintOnEdit": True}
        self.assertEqual(trust.compute_hash(first), trust.compute_hash(reordered))
        self.assertEqual(len(trust.compute_hash(first)), 64)
        for key, value in (("testCommand", ["npm", "run", "x"]), ("lintCheckCommand", ["a"]),
                           ("goldenCommand", ["g", "{case}", "{actual}"]), ("apiExportCommand", ["e"]),
                           ("lintRules", [])):
            changed = dict(first, **{key: value})
            self.assertNotEqual(trust.compute_hash(first), trust.compute_hash(changed), key)

    def test_store_and_check(self):
        """[api-18] Commands are trusted only when the stored hash equals the current hash."""
        self.make_blueprint(areas=())
        config = {"testCommand": ["python", "run.py"]}
        self.assertFalse(trust.is_trusted(self.root, config))
        trust.store_trust(self.root, config)
        self.assertTrue((self.root / ".amber" / ".state" / "trust.json").is_file())
        self.assertTrue(trust.is_trusted(self.root, config))
        self.assertFalse(trust.is_trusted(self.root, {"testCommand": ["python", "evil.py"]}))
        self.assertTrue(trust.has_commands(config))
        self.assertFalse(trust.has_commands({"testCommand": None, "lintRules": []}))


def _case(name, status="passed", classname="suite.Class"):
    return junit.TestCaseResult(name, classname, status)


class TestEvaluationTests(ProjectTestCase):
    def write_report(self, body, name="junit.xml"):
        path = self.root / "reports" / name
        write(path, '<?xml version="1.0"?><testsuites><testsuite name="s">%s</testsuite></testsuites>' % body)
        return path

    def test_junit_status(self):
        """[api-23] A test is passed only without failure, error or skipped element."""
        path = self.write_report(
            '<testcase classname="a" name="ok [x-1]"/>'
            '<testcase classname="a" name="bad [x-2]"><failure message="m"/></testcase>'
            '<testcase classname="a" name="err [x-3]"><error message="m"/></testcase>'
            '<testcase classname="a" name="skip [x-4]"><skipped/></testcase>')
        statuses = {c.name: c.status for c in junit.parse_junit(path)}
        self.assertEqual(statuses, {"ok [x-1]": "passed", "bad [x-2]": "failed", "err [x-3]": "error",
                                    "skip [x-4]": "skipped"})

    def test_rule_passes_only_with_all_tagged_tests_passed(self):
        """[api-23] A rule passes when at least one test is tagged with it and all its tagged tests passed."""
        regex = testresults.compile_tag_pattern(None)
        cases = [_case("a [fees-1]"), _case("b [fees-1]"), _case("c [fees-2]"), _case("d [fees-2]", "failed"),
                 _case("e [fees-3]", "skipped"), _case("untagged")]
        outcomes = testresults.evaluate_cases(cases, regex)
        self.assertEqual(outcomes["fees-1"].state, testresults.PASS)
        self.assertEqual(outcomes["fees-2"].state, testresults.FAIL)
        self.assertEqual(outcomes["fees-3"].state, testresults.FAIL)
        self.assertNotIn("untagged", outcomes)
        self.assertNotIn("fees-4", outcomes)

    def test_tag_in_class_name_and_multiple_tags(self):
        """[api-22] The tag pattern is tried against the name, then class name plus name, and finds several tags."""
        regex = testresults.compile_tag_pattern(None)
        cases = [_case("test_x", classname="mod.[fees-5] Suite"), _case("both [fees-1] and [members-2]")]
        outcomes = testresults.evaluate_cases(cases, regex)
        self.assertEqual(set(outcomes), {"fees-5", "fees-1", "members-2"})

    def test_underscore_pattern_translates(self):
        """[data-64] A tag pattern with underscores is translated to rule IDs with hyphens."""
        regex = testresults.compile_tag_pattern(r"(?P<rule>[a-z][a-z0-9_]*_F?[0-9]+)__")
        outcomes = testresults.evaluate_cases([_case("fees_3__half_fee"), _case("rebuild_config_12__x")],
                                              regex)
        self.assertEqual(set(outcomes), {"fees-3", "rebuild-config-12"})
        with self.assertRaises(ValueError):
            testresults.compile_tag_pattern(r"\[(\w+)\]")

    def _config(self, command, report=True, tag_files=True):
        config = {"testCommand": command, "testPaths": ["tests/**"],
                  "testReport": {"format": "junit", "path": "reports/junit.xml"} if report else None,
                  "testRuleTagPattern": testresults.DEFAULT_TAG_PATTERN}
        if tag_files:
            write(self.root / "tests" / "test_a.py", 'def test_a():\n    """[fees-1] one"""\n\ndef test_b():\n    """[fees-2] two [fees-3]"""\n')
        return config

    def test_precise_mode_runs_and_reads_report(self):
        """[api-22] In precise mode the command runs and the JUnit report decides per rule."""
        self.make_blueprint(areas=())
        report = ('<testcase name=\\"ok [fees-1]\\"/><testcase name=\\"no [fees-2]\\"><failure/></testcase>')
        script = ("import os; os.makedirs('reports', exist_ok=True); open('reports/junit.xml','w').write("
                  "'<testsuites><testsuite>%s</testsuite></testsuites>')" % report)
        config = self._config([sys.executable, "-c", script])
        trust.store_trust(self.root, config)
        run = testresults.run_tests(self.root, config)
        self.assertEqual(run.mode, "precise")
        self.assertTrue(run.executed)
        self.assertEqual(run.outcome("fees-1").state, testresults.PASS)
        self.assertEqual(run.outcome("fees-2").state, testresults.FAIL)
        self.assertEqual(run.outcome("fees-9").state, testresults.UNTESTED)

    def test_missing_or_old_report_counts_as_not_passed(self):
        """[api-24] A missing report, or one older than the run, makes every test count as not passed."""
        self.make_blueprint(areas=())
        config = self._config([sys.executable, "-c", "pass"])
        trust.store_trust(self.root, config)
        run = testresults.run_tests(self.root, config)
        self.assertEqual(run.outcome("fees-1").state, testresults.FAIL)
        self.assertIn("missing", run.outcome("fees-1").reason)
        old = self.write_report('<testcase name="ok [fees-1]"/>')
        past = time.time() - 3600
        os.utime(str(old), (past, past))
        run = testresults.run_tests(self.root, config)
        self.assertEqual(run.outcome("fees-1").state, testresults.FAIL)
        self.assertIn("older", run.outcome("fees-1").reason)

    def test_coarse_mode(self):
        """[api-25] In coarse mode every tagged rule passes when the command exits with 0, otherwise none."""
        self.make_blueprint(areas=())
        config = self._config([sys.executable, "-c", "pass"], report=False)
        trust.store_trust(self.root, config)
        run = testresults.run_tests(self.root, config)
        self.assertEqual(run.mode, "coarse")
        self.assertEqual({r for r, o in run.outcomes.items() if o.passed}, {"fees-1", "fees-2", "fees-3"})
        self.assertEqual(run.outcome("fees-4").state, testresults.UNTESTED)
        failing = dict(config, testCommand=[sys.executable, "-c", "import sys; sys.exit(1)"])
        trust.store_trust(self.root, failing)
        run = testresults.run_tests(self.root, failing)
        self.assertFalse(any(o.passed for o in run.outcomes.values()))
        self.assertEqual(len(run.outcomes), 3)

    def test_untrusted_or_missing_command_is_unverified(self):
        """[api-9] A test run that cannot be performed is unverified, never passed."""
        self.make_blueprint(areas=())
        config = self._config([sys.executable, "-c", "pass"], report=False)
        run = testresults.run_tests(self.root, config)
        self.assertFalse(run.executed)
        self.assertIn("not trusted", run.unverified)
        self.assertFalse(any(o.passed for o in run.outcomes.values()))
        none = testresults.run_tests(self.root, dict(config, testCommand=None))
        self.assertIn("no testCommand", none.unverified)

    def test_tag_scan(self):
        """[api-26] The tag scan finds tags in test files, also with underscore patterns and non-ASCII paths."""
        write(self.root / "tests" / "sub \u00e4" / "test_x.py", "# [fees-1] a\n# [nope-2] [fees-1]\n")
        write(self.root / "src" / "x.py", "# [fees-9] not a test file\n")
        tags = testresults.scan_tags(self.root, ["tests/**"], None)
        self.assertEqual(set(tags), {"fees-1", "nope-2"})
        self.assertEqual(len(tags["fees-1"]), 2)
        self.assertEqual(tags["nope-2"][0][1], 2)
        under = testresults.scan_tags(self.root, ["tests/**"], r"(?P<rule>[a-z]+_F?[0-9]+)__")
        self.assertEqual(under, {})
        self.assertEqual(testresults.scan_tags(self.root, [], None), {})


if __name__ == "__main__":
    unittest.main()
