"""Members and membership changes (area: members)."""
import datetime

from data import ClubError, parse_date

ADULT_AGE = 18


def add_member(db, name, birth_year, address, joined, iban=""):
    """Add a member and return the record. Member numbers are never reused."""
    name = (name or "").strip()
    if not name:
        raise ClubError("the member needs a name")
    try:
        birth_year = int(birth_year)
    except (TypeError, ValueError):
        raise ClubError("the birth year must be a number")
    if not 1900 <= birth_year <= datetime.date.today().year:
        raise ClubError("the birth year must be between 1900 and this year")
    parse_date(joined)
    member = {"id": db["next_member_id"], "name": name, "birth_year": birth_year,
              "address": " ".join((address or "").split()), "joined": joined, "left": None, "iban": iban or ""}
    db["next_member_id"] += 1
    db["members"].append(member)
    return member


def find(db, member_id):
    for member in db["members"]:
        if member["id"] == int(member_id):
            return member
    raise ClubError("there is no member %s" % member_id)


def leave(db, member_id, left):
    """A leaving member keeps the record and gets a leave date."""
    member = find(db, member_id)
    if member["left"]:
        raise ClubError("member %s has already left" % member_id)
    parse_date(left)
    member["left"] = left
    return member


def is_child(member, year):
    return year - member["birth_year"] < ADULT_AGE


def active_in_year(member, year):
    """True when the member belongs to the club at some point of the year."""
    if parse_date(member["joined"]).year > year:
        return False
    return member["left"] is None or parse_date(member["left"]).year >= year


def is_active(member):
    return member["left"] is None


def families(db, year):
    """Family = members with the same billing address; children count. Returns {address: [members]}."""
    groups = {}
    for member in db["members"]:
        if active_in_year(member, year) and member["address"]:
            groups.setdefault(member["address"].lower(), []).append(member)
    return {key: people for key, people in groups.items() if len(people) > 1}
