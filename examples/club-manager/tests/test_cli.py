import io
import os
import subprocess
import sys
import tempfile
import unittest

import helpers
import club


def run_cli(*argv):
    out = io.StringIO()
    err = io.StringIO()
    old = sys.stderr
    sys.stderr = err
    try:
        code = club.main(list(argv), out)
    finally:
        sys.stderr = old
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "club.json")
        self.old = os.environ.get("CLUB_DATA")
        os.environ["CLUB_DATA"] = self.path

    def tearDown(self):
        if self.old is None:
            os.environ.pop("CLUB_DATA", None)
        else:
            os.environ["CLUB_DATA"] = self.old
        self.tmp.cleanup()

    def add_anna(self):
        return run_cli("member", "add", "--name", "Anna Berg", "--birth-year", "1985", "--address", "Lindenweg 4",
                       "--joined", "2020-03-01", "--iban", "DE02120300000000202051")

    def test_member_add(self):
        """[api-1] member add prints the number and exits with 0."""
        self.assertEqual(self.add_anna(), (0, "Member 1 added.\n", ""))

    def test_member_leave(self):
        """[api-2] member leave prints the number and exits with 0."""
        self.add_anna()
        self.assertEqual(run_cli("member", "leave", "1", "2025-12-31"), (0, "Member 1 left.\n", ""))

    def test_fees_lines(self):
        """[api-3] fees prints one line per billed member with two decimals."""
        self.add_anna()
        run_cli("member", "add", "--name", "Ben Berg", "--birth-year", "2012", "--joined", "2023-09-15")
        code, out, _ = run_cli("fees", "--year", "2026")
        self.assertEqual((code, out), (0, "1 Anna Berg: 60.00 EUR\n2 Ben Berg: 30.00 EUR\n"))

    def test_export_bank(self):
        """[api-4] export-bank writes the file and prints the number of payments."""
        self.add_anna()
        target = os.path.join(self.tmp.name, "export.xml")
        code, out, _ = run_cli("export-bank", "--year", "2026", "--out", target)
        self.assertEqual((code, out), (0, "Exported 1 payments.\n"))
        with open(target, encoding="utf-8") as handle:
            self.assertIn('<bankexport format="xyz" version="1">', handle.read())

    def test_member_without_iban_left_out(self):
        """[fees-9] A member without an IBAN is billed but not exported."""
        run_cli("member", "add", "--name", "Eva Lund", "--birth-year", "1995", "--joined", "2021-05-05")
        self.assertIn("Eva Lund: 60.00 EUR", run_cli("fees", "--year", "2026")[1])
        target = os.path.join(self.tmp.name, "export.xml")
        self.assertEqual(run_cli("export-bank", "--year", "2026", "--out", target)[1], "Exported 0 payments.\n")

    def test_events(self):
        """[api-5] event add and event signup print their result lines."""
        self.add_anna()
        run_cli("member", "add", "--name", "Ben", "--birth-year", "2012", "--joined", "2023-09-15")
        self.assertEqual(run_cli("event", "add", "Party", "2026-07-18", "--capacity", "1")[1], "Event 1 added.\n")
        self.assertEqual(run_cli("event", "signup", "1", "1")[1], "Signed up.\n")
        self.assertEqual(run_cli("event", "signup", "1", "1")[1], "Already signed up.\n")
        self.assertEqual(run_cli("event", "signup", "1", "2")[1], "On the waiting list.\n")

    def test_failure_exit_code(self):
        """[api-6] A failing command writes error: to stderr, changes no data and exits with 2."""
        code, out, err = run_cli("member", "leave", "7", "2025-12-31")
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("error: "))
        self.assertFalse(os.path.exists(self.path))

    def test_data_file_from_environment(self):
        """[integrations-1] The data file named by CLUB_DATA is the one that is written."""
        self.add_anna()
        self.assertTrue(os.path.exists(self.path))

    def test_script_entry_point(self):
        """[api-6] The script exits with 2 on an unknown member, seen from outside."""
        script = os.path.join(helpers.ROOT, "src", "club.py")
        env = dict(os.environ, CLUB_DATA=self.path)
        done = subprocess.run([sys.executable, script, "member", "leave", "9", "2026-01-01"], env=env,
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)
        self.assertIn("error: there is no member 9", done.stderr)
