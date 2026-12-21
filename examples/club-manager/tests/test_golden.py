import json
import os
import subprocess
import sys
import tempfile
import unittest

import helpers

CASE = os.path.join(helpers.ROOT, ".amber", "behavior", "fees", "examples", "bank-export-basic")
ADAPTER = os.path.join(helpers.ROOT, "tools", "golden_adapter.py")


class GoldenTests(unittest.TestCase):
    def test_bank_export_matches_attachment_format(self):
        """[fees-F1] The bank export of the golden case equals the expected XYZ file."""
        with tempfile.TemporaryDirectory() as tmp:
            actual = os.path.join(tmp, "actual.xml")
            done = subprocess.run([sys.executable, ADAPTER, CASE, actual], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(actual, encoding="utf-8", newline="") as handle:
                text = handle.read()
        with open(os.path.join(CASE, "expected.xml"), encoding="utf-8", newline="") as handle:
            expected = handle.read().replace("\r\n", "\n")
        self.assertEqual(text, expected)
        self.assertEqual(text.count("<payment>"), 3)
        self.assertTrue(text.endswith("</bankexport>\n"))

    def test_case_declares_its_rules(self):
        """[fees-F1] The golden case names the fixed requirement it protects."""
        with open(os.path.join(CASE, "case.json"), encoding="utf-8") as handle:
            self.assertIn("fees-F1", json.load(handle)["rules"])
