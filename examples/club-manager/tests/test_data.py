import json
import os
import tempfile
import unittest

import helpers
import data
import members


class DataTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "club.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_location_from_environment(self):
        """[data-1] The data file comes from CLUB_DATA, default club-data.json."""
        old = os.environ.pop("CLUB_DATA", None)
        try:
            self.assertEqual(data.data_path(), "club-data.json")
            os.environ["CLUB_DATA"] = self.path
            self.assertEqual(data.data_path(), self.path)
        finally:
            os.environ.pop("CLUB_DATA", None)
            if old is not None:
                os.environ["CLUB_DATA"] = old

    def test_numbers_are_not_reused(self):
        """[data-2] Member numbers are positive integers and never reused."""
        db = helpers.make_db(("Anna", 1985, "2020-01-01"), ("Ben", 2012, "2020-01-01"))
        members.leave(db, 2, "2026-01-01")
        third = members.add_member(db, "Carla", 1990, "", "2026-02-01")
        self.assertEqual([m["id"] for m in db["members"]], [1, 2, 3])
        self.assertEqual(third["id"], 3)

    def test_dates_are_iso(self):
        """[data-3] Dates are ISO dates; other spellings are refused."""
        self.assertEqual(data.parse_date("2026-07-01").isoformat(), "2026-07-01")
        with self.assertRaises(data.ClubError):
            data.parse_date("01.07.2026")

    def test_version_1_stays_readable(self):
        """[data-4] A file with version 1 is read; another version is refused."""
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump({"version": 1, "next_member_id": 2, "next_event_id": 1, "events": [],
                       "members": [{"id": 1, "name": "Anna", "birth_year": 1985, "address": "", "joined": "2020-01-01",
                                    "left": None, "iban": ""}]}, handle)
        self.assertEqual(data.load(self.path)["members"][0]["name"], "Anna")
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump({"version": 2}, handle)
        with self.assertRaises(data.ClubError):
            data.load(self.path)

    def test_save_roundtrip(self):
        """[data-1] Saved data is read back unchanged and no temporary file remains."""
        db = helpers.make_db(("Anna", 1985, "2020-01-01"))
        data.save(db, self.path)
        self.assertEqual(data.load(self.path), db)
        self.assertEqual(os.listdir(self.tmp.name), ["club.json"])
