"""Yearly fees (area: fees)."""
from data import parse_date
from members import active_in_year, is_child

CHILD_FEE_CENTS = 3000
ADULT_FEE_CENTS = 6000


def yearly_fee_cents(member, year):
    """Child 30 EUR, adult 60 EUR; half of it for members who join from July of the billing year."""
    fee = CHILD_FEE_CENTS if is_child(member, year) else ADULT_FEE_CENTS
    joined = parse_date(member["joined"])
    if joined.year == year and joined.month >= 7:
        fee //= 2
    return fee


def billing(db, year):
    """[(member, cents)] of every member who is billed for the year, ordered by member number."""
    rows = [(m, yearly_fee_cents(m, year)) for m in db["members"] if active_in_year(m, year)]
    return sorted(rows, key=lambda row: row[0]["id"])


def format_amount(cents):
    return "%d.%02d" % divmod(cents, 100)
