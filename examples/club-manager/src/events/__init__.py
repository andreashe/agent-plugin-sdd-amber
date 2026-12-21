"""Club events and sign-ups (area: events)."""
from data import ClubError, parse_date
from members import find, is_active


def add_event(db, name, date_text, capacity):
    name = (name or "").strip()
    if not name:
        raise ClubError("the event needs a name")
    parse_date(date_text)
    try:
        capacity = int(capacity)
    except (TypeError, ValueError):
        raise ClubError("the capacity must be a number")
    if capacity < 1:
        raise ClubError("the capacity must be at least 1")
    event = {"id": db["next_event_id"], "name": name, "date": date_text, "capacity": capacity,
             "participants": [], "waiting": []}
    db["next_event_id"] += 1
    db["events"].append(event)
    return event


def find_event(db, event_id):
    for event in db["events"]:
        if event["id"] == int(event_id):
            return event
    raise ClubError("there is no event %s" % event_id)


def signup(db, event_id, member_id):
    """Return 'confirmed', 'waiting' or 'already'. Only active members can sign up."""
    event = find_event(db, event_id)
    member = find(db, member_id)
    if not is_active(member):
        raise ClubError("member %s has left the club" % member_id)
    if member["id"] in event["participants"] or member["id"] in event["waiting"]:
        return "already"
    if len(event["participants"]) < event["capacity"]:
        event["participants"].append(member["id"])
        return "confirmed"
    event["waiting"].append(member["id"])
    return "waiting"
