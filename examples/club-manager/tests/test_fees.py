import time
import unittest

import helpers
import fees


class FeeTests(unittest.TestCase):
    def test_child_fee(self):
        """[fees-1] A child pays 30 EUR per year."""
        db = helpers.make_db(("Ben", 2012, "2020-01-01"))
        self.assertEqual(fees.yearly_fee_cents(db["members"][0], 2026), 3000)

    def test_adult_fee(self):
        """[fees-2] An adult pays 60 EUR per year."""
        db = helpers.make_db(("Anna", 1985, "2020-01-01"))
        self.assertEqual(fees.yearly_fee_cents(db["members"][0], 2026), 6000)

    def test_half_fee_from_july(self):
        """[fees-3] Members joining from July onwards pay half the yearly fee in their join year."""
        db = helpers.make_db(("June", 1985, "2026-06-30"), ("July", 1985, "2026-07-01"), ("Child", 2015, "2026-12-01"))
        june, july, child = db["members"]
        self.assertEqual(fees.yearly_fee_cents(june, 2026), 6000)
        self.assertEqual(fees.yearly_fee_cents(july, 2026), 3000)
        self.assertEqual(fees.yearly_fee_cents(child, 2026), 1500)
        self.assertEqual(fees.yearly_fee_cents(july, 2027), 6000)

    def test_left_before_year_not_billed(self):
        """[fees-5] A member who left before the billing year started is not billed."""
        db = helpers.make_db(("Dirk", 1978, "2019-01-01"), ("Anna", 1985, "2019-01-01"))
        db["members"][0]["left"] = "2025-12-31"
        db["members"][1]["left"] = "2026-03-01"
        self.assertEqual([m["name"] for m, _ in fees.billing(db, 2026)], ["Anna"])
        self.assertEqual([m["name"] for m, _ in fees.billing(db, 2025)], ["Dirk", "Anna"])

    def test_amount_format(self):
        """[fees-1] Amounts are shown with two decimals."""
        self.assertEqual(fees.format_amount(3000), "30.00")
        self.assertEqual(fees.format_amount(1505), "15.05")

    def test_bulk_billing_is_fast(self):
        """[fees-6] Billing 10,000 members takes well under two seconds."""
        db = helpers.make_db(*[("Member %d" % i, 1980 + i % 30, "2020-01-01") for i in range(10000)])
        started = time.time()
        self.assertEqual(len(fees.billing(db, 2026)), 10000)
        self.assertLess(time.time() - started, 2.0)
