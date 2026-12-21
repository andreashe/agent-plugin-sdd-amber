import unittest

import helpers
import data
import events


class EventTests(unittest.TestCase):
    def setUp(self):
        self.db = helpers.make_db(("Anna", 1985, "2020-01-01"), ("Ben", 2012, "2020-01-01"),
                                  ("Carla", 1990, "2020-01-01"), ("Dirk", 1978, "2019-01-01"))
        self.event = events.add_event(self.db, "Summer party", "2026-07-18", 2)

    def test_event_fields(self):
        """[events-1] An event has a name, a date and a capacity of at least 1."""
        self.assertEqual((self.event["name"], self.event["date"], self.event["capacity"]),
                         ("Summer party", "2026-07-18", 2))
        with self.assertRaises(data.ClubError):
            events.add_event(self.db, "Nothing", "2026-07-18", 0)
        with self.assertRaises(data.ClubError):
            events.add_event(self.db, "Bad date", "18.07.2026", 5)

    def test_only_active_members(self):
        """[events-2] A member who has left cannot sign up."""
        self.db["members"][3]["left"] = "2025-12-31"
        with self.assertRaises(data.ClubError):
            events.signup(self.db, 1, 4)
        self.assertEqual(events.signup(self.db, 1, 1), "confirmed")

    def test_waiting_list(self):
        """[events-3] A sign-up beyond the capacity goes to the waiting list in order."""
        results = [events.signup(self.db, 1, member_id) for member_id in (1, 2, 3, 4)]
        self.assertEqual(results, ["confirmed", "confirmed", "waiting", "waiting"])
        self.assertEqual(self.event["waiting"], [3, 4])

    def test_signup_twice(self):
        """[events-4] Signing up twice has no further effect."""
        events.signup(self.db, 1, 1)
        self.assertEqual(events.signup(self.db, 1, 1), "already")
        self.assertEqual(self.event["participants"], [1])
