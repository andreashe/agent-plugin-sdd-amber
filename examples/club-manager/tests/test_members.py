import unittest

import helpers  # noqa: F401
import data
import members


class MemberTests(unittest.TestCase):
    def test_member_record(self):
        """[members-1] A member has name, birth year, address, join date and an optional IBAN."""
        db = data.new_db()
        member = members.add_member(db, "Anna Berg", 1985, "Lindenweg 4", "2020-03-01", "DE02120300000000202051")
        self.assertEqual((member["name"], member["birth_year"], member["address"], member["joined"], member["iban"]),
                         ("Anna Berg", 1985, "Lindenweg 4", "2020-03-01", "DE02120300000000202051"))
        self.assertEqual(members.add_member(db, "Ben", 2012, "", "2023-01-01")["iban"], "")

    def test_child_or_adult(self):
        """[members-2] Younger than 18 in the billing year is a child, otherwise an adult."""
        member = {"birth_year": 2008}
        self.assertTrue(members.is_child(member, 2025))
        self.assertFalse(members.is_child(member, 2026))

    def test_leaving_keeps_record(self):
        """[members-3] A member who leaves keeps the record and gets a leave date."""
        db = helpers.make_db(("Dirk", 1978, "2019-01-01"))
        members.leave(db, 1, "2025-12-31")
        self.assertEqual(len(db["members"]), 1)
        self.assertEqual(db["members"][0]["left"], "2025-12-31")
        self.assertFalse(members.is_active(db["members"][0]))
        with self.assertRaises(data.ClubError):
            members.leave(db, 1, "2026-01-01")

    def test_family_by_address(self):
        """[members-4] Members with the same billing address form a family, children count."""
        db = helpers.make_db(("Anna", 1985, "2020-01-01", "Lindenweg 4"), ("Ben", 2012, "2020-01-01", "lindenweg  4"),
                             ("Carla", 1990, "2020-01-01", "Marktplatz 1"))
        groups = members.families(db, 2026)
        self.assertEqual(len(groups), 1)
        self.assertEqual([m["name"] for m in list(groups.values())[0]], ["Anna", "Ben"])

    def test_address_is_one_line(self):
        """[members-6] The billing address is one line of text; line breaks collapse into spaces."""
        db = data.new_db()
        member = members.add_member(db, "Anna", 1985, "Lindenweg 4\n12345 Neustadt", "2020-01-01")
        self.assertEqual(member["address"], "Lindenweg 4 12345 Neustadt")

    def test_invalid_member(self):
        """[members-7] An empty name or an implausible birth year makes adding the member fail."""
        db = data.new_db()
        for name, birth in (("", 1990), ("  ", 1990), ("Anna", 1850), ("Anna", 3000), ("Anna", "abc")):
            with self.assertRaises(data.ClubError):
                members.add_member(db, name, birth, "", "2020-01-01")
        self.assertEqual(db["members"], [])
