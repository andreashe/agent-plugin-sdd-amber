"""The example project ``examples/club-manager`` works with the plugin: validate, status, golden, inbox, audit, promote."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from helpers import ROOT, run_cli  # noqa: E402

from sdd_amber.machine import validator  # noqa: E402

EXAMPLE = ROOT / "examples" / "club-manager"
GENERATED = ("__pycache__", ".state", "reports", "status.json", "progress.json")


def copy_example(target):
    shutil.copytree(str(EXAMPLE), str(target), ignore=shutil.ignore_patterns(*GENERATED))
    return target


class ExampleProjectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="club example "))
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        self.root = copy_example(self.tmp / "club")

    def cli(self, *args):
        return run_cli(list(args), self.root)

    def trusted(self):
        code, out, err = self.cli("trust")
        self.assertEqual(code, 0, out + err)

    def test_validate_has_no_errors(self):
        """[data-90] The example blueprint validates with 0 errors; its only warning is the planned rule without origin."""
        code, out, err = self.cli("validate", "--json")
        self.assertEqual(code, 0, out + err)
        doc = json.loads(out)
        self.assertEqual(doc["errors"], [])
        self.assertEqual([(w["code"], w["refs"]) for w in doc["warnings"]], [("rule-without-origin", ["events-5"])])

    def test_status_json_matches_schema(self):
        """[status-5] status --json of the example is valid against the status schema."""
        self.trusted()
        code, out, err = self.cli("status", "--json")
        self.assertEqual(code, 0, out + err)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "status"), [])
        self.assertEqual(doc["inbox"]["state"], "needs-user")

    def test_golden_case_passes(self):
        """[api-36] The golden case bank-export-basic passes through the adapter once the commands are trusted."""
        code, out, _ = self.cli("golden")
        self.assertEqual(code, 3, out)
        self.trusted()
        code, out, err = self.cli("golden", "--json")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(json.loads(out)["result"], "pass")

    def test_inbox_needs_user(self):
        """[api-11] The inbox of the example has open questions: inbox status exits with 10."""
        code, out, _ = self.cli("inbox", "status", "--json")
        self.assertEqual(code, 10, out)
        doc = json.loads(out)
        self.assertEqual(doc["state"], "needs-user")
        self.assertEqual([q["answerState"] for q in doc["questions"]], ["unanswered", "answered", "unanswered"])
        self.assertEqual([q["select"] for q in doc["questions"]], ["one", "many", "text"])
        self.assertEqual(validator.validate_named(doc, "inbox-status"), [])

    def test_audit_status(self):
        """[status-20] The audit shows the family discount as partial and one baseline."""
        code, out, err = self.cli("audit", "status", "--json")
        self.assertEqual(code, 0, out + err)
        features = json.loads(out)["features"]
        self.assertEqual([(f["title"], f["status"]) for f in features], [("Family discount", "partial")])
        index = json.loads((self.root / ".amber" / "audit" / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(len(index["baselines"]), 1)
        self.assertEqual(validator.validate_named(index, "audit-index"), [])

    def test_promote_leaves_planned_rules_planned(self):
        """[api-30] rules promote --all-planned does not promote rules without a passing tagged test."""
        self.trusted()
        amber = self.root / ".amber"
        specs = list(amber.glob("behavior/*/spec.md")) + list(amber.glob("layers/*/spec.md"))
        before = {str(p): p.read_text(encoding="utf-8") for p in specs}
        code, out, err = self.cli("rules", "promote", "--all-planned")
        self.assertNotIn("promoted to implemented", out + err)
        after = {str(p): p.read_text(encoding="utf-8") for p in specs}
        self.assertEqual(before, after)
        planned = [line.split("|")[1].strip() for text in after.values() for line in text.splitlines()
                   if "| planned |" in line]
        self.assertEqual(sorted(planned), ["events-5", "fees-7", "fees-8", "operations-2"])

    def test_own_test_suite_writes_junit_report(self):
        """[data-90] The example's own tests pass and write a JUnit report with tagged test names."""
        done = subprocess.run([sys.executable, "tests/run.py", "-q"], cwd=str(self.root), capture_output=True,
                              text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        report = (self.root / "tests" / "reports" / "junit.xml").read_text(encoding="utf-8")
        self.assertIn("[fees-F1]", report)
        self.assertIn("[events-3]", report)
        self.assertNotIn("<failure", report)

    def test_generated_files_are_not_in_the_example(self):
        """[data-90] The example folder holds no local or generated files."""
        found = [str(p.relative_to(EXAMPLE)) for p in EXAMPLE.rglob("*")
                 if p.name in ("__pycache__", ".state", "status.json", "progress.json", "reports")]
        self.assertEqual(found, [], "run tests only against the copy; delete generated files")


if __name__ == "__main__":
    unittest.main()
