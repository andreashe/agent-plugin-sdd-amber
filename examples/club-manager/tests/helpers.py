"""Shared helpers: puts src/ on the path and builds small data sets."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import data  # noqa: E402
import members  # noqa: E402


def make_db(*people):
    """people: (name, birth_year, joined[, address, iban]) tuples."""
    db = data.new_db()
    for person in people:
        name, birth, joined = person[:3]
        address = person[3] if len(person) > 3 else ""
        iban = person[4] if len(person) > 4 else ""
        members.add_member(db, name, birth, address, joined, iban)
    return db
