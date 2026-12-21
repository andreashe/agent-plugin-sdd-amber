#!/usr/bin/env python3
"""Mirror the whole blueprint for a dashboard and refresh it when log.jsonl grows (recipe 4).

usage: dashboard-mirror.py PROJECT_DIR OUT_DIR [--max-polls N] [--interval SECONDS]
env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
Writes OUT_DIR/export.json (the output of `sdd-amber export --json`) on the first poll and after every
poll that found new lines in .amber/.state/log.jsonl. The byte offset already read is kept in
OUT_DIR/log.offset, so a second run only reports what happened since the first.
exit:  0 done, 2 cannot run
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
import time


def export(project, out):
    cmd = shlex.split(os.environ.get("SDD_AMBER", "sdd-amber")) + ["-C", project, "export", "--json"]
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if done.returncode != 0:
        print("export failed: " + done.stdout.strip())
        return False
    doc = json.loads(done.stdout)
    with open(os.path.join(out, "export.json"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(done.stdout)
    print("exported rules=%d decisions=%d events=%d questions=%d" % (
        len(doc["rules"]), len(doc["decisions"]), len(doc["events"]), len(doc["questions"])))
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("out")
    ap.add_argument("--max-polls", type=int, default=1)
    ap.add_argument("--interval", type=float, default=10)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    log = os.path.join(args.project, ".amber", ".state", "log.jsonl")
    offset_file = os.path.join(args.out, "log.offset")
    first = not os.path.exists(offset_file)
    offset = 0 if first else int(open(offset_file).read())
    for poll in range(1, args.max_polls + 1):
        size = os.path.getsize(log) if os.path.exists(log) else 0
        lines = []
        if size < offset:  # rotated: start again
            offset = 0
            first = True
        if size > offset:
            with open(log, "rb") as handle:
                handle.seek(offset)
                lines = handle.read().decode("utf-8").splitlines()
        if first or lines:
            if lines and not first:
                print("poll %d: %d new log line(s)" % (poll, len(lines)))
                for line in lines:
                    entry = json.loads(line)
                    print("change: %s %s" % (entry["command"], " ".join(entry["changed"])))
            if not export(args.project, args.out):
                return 2
        else:
            print("poll %d: no change" % poll)
        first = False
        offset = size
        with open(offset_file, "w") as handle:
            handle.write(str(offset))
        if poll < args.max_polls:
            time.sleep(args.interval)
    return 0


if __name__ == "__main__":
    sys.exit(main())
