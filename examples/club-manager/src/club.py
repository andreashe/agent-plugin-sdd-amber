"""Command line of the club manager: ``python src/club.py <command>`` (area: api)."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import data  # noqa: E402
import events  # noqa: E402
import fees  # noqa: E402
import members  # noqa: E402
from fees import bank  # noqa: E402


def build_parser():
    parser = argparse.ArgumentParser(prog="club", description="Members, fees and events of a small club.")
    sub = parser.add_subparsers(dest="command", required=True)
    member = sub.add_parser("member").add_subparsers(dest="action", required=True)
    add = member.add_parser("add")
    add.add_argument("--name", required=True)
    add.add_argument("--birth-year", required=True)
    add.add_argument("--address", default="")
    add.add_argument("--joined", required=True)
    add.add_argument("--iban", default="")
    leave = member.add_parser("leave")
    leave.add_argument("id")
    leave.add_argument("date")
    fee = sub.add_parser("fees")
    fee.add_argument("--year", type=int, required=True)
    export = sub.add_parser("export-bank")
    export.add_argument("--year", type=int, required=True)
    export.add_argument("--out", required=True)
    event = sub.add_parser("event").add_subparsers(dest="action", required=True)
    eadd = event.add_parser("add")
    eadd.add_argument("name")
    eadd.add_argument("date")
    eadd.add_argument("--capacity", required=True)
    signup = event.add_parser("signup")
    signup.add_argument("event_id")
    signup.add_argument("member_id")
    return parser


def run(args, out):
    db = data.load()
    if args.command == "member" and args.action == "add":
        added = members.add_member(db, args.name, args.birth_year, args.address, args.joined, args.iban)
        out.write("Member %d added.\n" % added["id"])
    elif args.command == "member":
        done = members.leave(db, args.id, args.date)
        out.write("Member %d left.\n" % done["id"])
    elif args.command == "fees":
        for person, cents in fees.billing(db, args.year):
            out.write("%d %s: %s EUR\n" % (person["id"], person["name"], fees.format_amount(cents)))
        return 0
    elif args.command == "export-bank":
        text, count = bank.export_xyz(db, args.year)
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        out.write("Exported %d payments.\n" % count)
        return 0
    elif args.action == "add":
        added = events.add_event(db, args.name, args.date, args.capacity)
        out.write("Event %d added.\n" % added["id"])
    else:
        result = events.signup(db, args.event_id, args.member_id)
        out.write({"confirmed": "Signed up.", "waiting": "On the waiting list.",
                   "already": "Already signed up."}[result] + "\n")
    data.save(db)
    return 0


def main(argv=None, out=None):
    out = out or sys.stdout
    try:
        args = build_parser().parse_args(argv)
        return run(args, out)
    except data.ClubError as error:
        sys.stderr.write("error: %s\n" % error)
        return 2


if __name__ == "__main__":
    sys.exit(main())
