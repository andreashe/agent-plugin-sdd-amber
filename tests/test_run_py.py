"""``tests/run.py`` itself: JUnit report and test names."""
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE / "run.py"


class RunnerTests(unittest.TestCase):
    def run_in(self, source, *extra):
        tmp = tempfile.TemporaryDirectory(prefix="amber runner \u00e4 ")
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        (folder / "test_sample.py").write_text(source, encoding="utf-8")
        report = folder / "out" / "junit.xml"
        env = dict(os.environ, PYTHONUTF8="1")
        proc = subprocess.run([sys.executable, str(RUN), "--tests-dir", str(folder), "--report", str(report)] + list(extra),
                              capture_output=True, text=True, encoding="utf-8", env=env)
        return proc, report

    SOURCE = (
        "import unittest\n"
        "class T(unittest.TestCase):\n"
        "    def test_pass(self):\n"
        "        '''[fees-3] first line.\n\n        second line'''\n"
        "    def test_fail(self):\n"
        "        '''[fees-4] fails.'''\n"
        "        self.fail('boom')\n"
        "    def test_skip(self):\n"
        "        '''[fees-5] skipped.'''\n"
        "        self.skipTest('no')\n"
        "    def test_plain(self):\n"
        "        pass\n")

    def test_report_written_with_tagged_names(self):
        """[tech-11][tech-12] run.py writes a JUnit report whose test names are the method name plus the first docstring line."""
        proc, report = self.run_in(self.SOURCE)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        root = ET.parse(str(report)).getroot()
        cases = {c.get("name"): c for c in root.iter("testcase")}
        self.assertIn("test_pass [fees-3] first line.", cases)
        self.assertIn("test_plain", cases)
        self.assertIsNotNone(cases["test_fail [fees-4] fails."].find("failure"))
        self.assertIsNotNone(cases["test_skip [fees-5] skipped."].find("skipped"))
        self.assertIsNone(cases["test_pass [fees-3] first line."].find("failure"))

    def test_exit_code_zero_when_green(self):
        """[tech-11] The exit code is 0 when all tests pass."""
        proc, report = self.run_in("import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(report.is_file())

    def test_reads_back_with_the_plugin_parser(self):
        """[tech-12] The plugin's own JUnit parser and tag pattern read the report precisely."""
        sys.path.insert(0, str(HERE.parent / "scripts"))
        from sdd_amber.platform import junit, testresults
        proc, report = self.run_in(self.SOURCE)
        cases = junit.parse_junit(report)
        pattern = testresults.compile_tag_pattern(None)
        tags = {tag for case in cases for tag in testresults.rules_in_text(pattern, case.name)}
        self.assertEqual(tags, {"fees-3", "fees-4", "fees-5"})


if __name__ == "__main__":
    unittest.main()
