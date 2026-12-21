"""Golden adapter: ``python tools/golden_adapter.py <case-folder> <actual-output-file>``.

Reads ``case.json`` and the input CSV of a golden case, builds the club data and writes the bank export
that ``club export-bank`` would write. Configured in .amber/amber.json as ``goldenCommand``.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import data  # noqa: E402
import members  # noqa: E402
from fees import bank  # noqa: E402


def main(case_dir, actual):
    with open(os.path.join(case_dir, "case.json"), encoding="utf-8") as handle:
        case = json.load(handle)
    args = case.get("args", {})
    if args.get("format", "xyz") != "xyz":
        sys.stderr.write("unsupported bank format\n")
        return 2
    db = data.new_db()
    with open(os.path.join(case_dir, case["input"]), encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            member = members.add_member(db, row["name"], row["birth_year"], row["address"], row["joined"], row["iban"])
            if row.get("left"):
                members.leave(db, member["id"], row["left"])
    text, _ = bank.export_xyz(db, int(args["year"]))
    with open(actual, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
