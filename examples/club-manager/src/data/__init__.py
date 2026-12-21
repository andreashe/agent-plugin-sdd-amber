"""Storage of the club data in one JSON file (area: data)."""
import datetime
import json
import os

DEFAULT_FILE = "club-data.json"
FORMAT_VERSION = 1


class ClubError(Exception):
    """A problem the user can fix; the command line prints it and exits with code 2."""


def data_path():
    """The data file: environment variable CLUB_DATA, else ./club-data.json."""
    return os.environ.get("CLUB_DATA") or DEFAULT_FILE


def new_db():
    return {"version": FORMAT_VERSION, "next_member_id": 1, "next_event_id": 1, "members": [], "events": []}


def load(path=None):
    path = path or data_path()
    if not os.path.exists(path):
        return new_db()
    with open(path, encoding="utf-8") as handle:
        try:
            db = json.load(handle)
        except ValueError:
            raise ClubError("the data file %s is not valid JSON" % path)
    if db.get("version") != FORMAT_VERSION:
        raise ClubError("the data file %s has an unknown version" % path)
    return db


def save(db, path=None):
    """Write to a temporary file first, so a crash never leaves a half-written data file."""
    path = path or data_path()
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(db, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.replace(temp, path)


def parse_date(text):
    """Dates are ISO strings (YYYY-MM-DD)."""
    try:
        return datetime.date.fromisoformat(text)
    except (TypeError, ValueError):
        raise ClubError("'%s' is not a date; use YYYY-MM-DD" % text)
