#!/usr/bin/env python3
"""Show where a run stands and raise an alarm when it needs attention (recipe 7).

usage: progress-monitor.py (PROGRESS_JSON | PROJECT_DIR) [--now ISO8601]
Reads .amber/progress.json only (no sdd-amber call). "stalled" is computed as the specification says:
the run is `running`, but `updatedAt` is older than the longest step duration of the run plus 15 minutes.
--now fixes the clock (for tests); the default is the current time.
exit:  0 running normally or done, 20 paused, 21 blocked, 22 stalled, 23 aborted, 2 file not found
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone


def parse(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--now")
    args = ap.parse_args()
    path = args.path
    if os.path.isdir(path):
        path = os.path.join(path, ".amber", "progress.json")
    if not os.path.exists(path):
        print("no progress file: " + path)
        return 2
    with open(path, encoding="utf-8") as handle:
        doc = json.load(handle)
    run, current, counts = doc["run"], doc["current"], doc["counts"]
    area = current["area"]["ref"] if current and current.get("area") else "-"
    line = "%s %s %d%% phase=%s area=%s steps %d/%d rules %d/%d" % (
        run["kind"], run["state"], doc["percent"]["steps"], current["phase"] if current else "-", area,
        counts["steps"]["done"], counts["steps"]["total"], counts["rules"]["done"], counts["rules"]["total"])
    estimate = doc.get("estimate")
    if estimate:
        line += " estimate %ds finish %s (%s confidence)" % (
            estimate["remainingSeconds"], estimate["finishAt"], estimate["confidence"])
    else:
        line += " estimate none"
    print(line)
    state = run["state"]
    if state == "paused":
        print("ALARM paused: %s" % run["reason"])
        return 20
    if state == "blocked":
        print("ALARM blocked: %s" % run["reason"])
        return 21
    if state == "aborted":
        print("ALARM aborted: %s" % run["reason"])
        return 23
    if state == "running":
        now = parse(args.now) if args.now else datetime.now(timezone.utc)
        longest = max([s["durationSeconds"] or 0 for s in doc["steps"]] + [0])
        age = (now - parse(run["updatedAt"])).total_seconds()
        if age > longest + 900:
            print("ALARM stalled: no update for %d s (limit %d s)" % (age, longest + 900))
            return 22
    return 0


if __name__ == "__main__":
    sys.exit(main())
