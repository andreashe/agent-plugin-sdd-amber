#!/usr/bin/env python3
"""Follow a wish or a feature to "done" through the audit index (recipe 2, part 2).

usage: follow-feature.py PROJECT_DIR (--event E00002 | --note <inbox file name>)
                         [--max-polls N] [--interval SECONDS]
env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
A note shows up in the audit index once /sdd-amber:resolve has turned it into a feature event: the
event lists the archived note under "sources".
exit:  0 done, 3 not done after --max-polls, 4 dropped, 2 cannot run
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--event")
    group.add_argument("--note")
    ap.add_argument("--max-polls", type=int, default=20)
    ap.add_argument("--interval", type=float, default=60)
    args = ap.parse_args()
    cmd = shlex.split(os.environ.get("SDD_AMBER", "sdd-amber")) + ["-C", args.project, "audit", "status", "--json"]
    for poll in range(1, args.max_polls + 1):
        done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if done.returncode != 0:
            print("cannot read the audit status: " + done.stdout.strip())
            return 2
        feature = None
        for item in json.loads(done.stdout)["features"]:
            names = [s["path"].split("/")[-1] for s in item["sources"]]
            if item["event"] == args.event or (args.note and args.note in names):
                feature = item
        if feature is None:
            print("poll %d/%d: not processed yet: %s" % (poll, args.max_polls, args.event or args.note))
        else:
            reqs = ", ".join("%s %s" % (r["id"].split(".")[1], r["status"]) for r in feature["requirements"])
            print('poll %d/%d: %s "%s" status=%s requirements: %s'
                  % (poll, args.max_polls, feature["event"], feature["title"], feature["status"], reqs))
            if feature["status"] == "done":
                return 0
            if feature["status"] == "dropped":
                return 4
        if poll < args.max_polls:
            time.sleep(args.interval)
    return 3


if __name__ == "__main__":
    sys.exit(main())
