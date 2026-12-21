"""The plugin's own blueprint (``.amber/``) is valid and its generated files are current."""
import json
import sys
import unittest
from pathlib import Path

from helpers import ROOT, run_cli

from sdd_amber.blueprint import index as index_mod
from sdd_amber.blueprint import validate as validate_mod
from sdd_amber.blueprint.model import Blueprint


class OwnBlueprintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bp = Blueprint(ROOT)

    def test_validates_without_errors(self):
        """[data-90] The plugin's own blueprint validates without errors."""
        errors = validate_mod.errors_of(validate_mod.validate(self.bp))
        self.assertEqual([(e.code, e.path, e.message) for e in errors], [])

    def test_generated_files_are_current(self):
        """[data-45] Regenerating the decision indexes and README block reproduces the files byte for byte."""
        self.assertEqual(index_mod.stale_files(self.bp), [])

    def test_index_dry_run_is_clean(self):
        """[data-90] index --check on the own blueprint reports nothing to change."""
        code, out, err = run_cli(["index", "--check"], ROOT)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
