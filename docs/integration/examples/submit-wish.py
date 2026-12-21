#!/usr/bin/env python3
"""Hand a wish from a ticket system to the project (recipe 2, part 1).

usage: submit-wish.py PROJECT_DIR "<text>" [--areas fees,members] [--kind feature|note] [--source ticketsystem]
env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
prints: "submitted <ref>" and "note <file name>"; the file name is what follow-feature.py looks for
exit:  0 submitted, 1 refused by sdd-amber (the error is printed), 2 cannot run
"""
import argparse
import json
import os
import shlex
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("text")
    ap.add_argument("--areas")
    ap.add_argument("--kind", default="feature")
    ap.add_argument("--source", default="ticketsystem")
    args = ap.parse_args()
    cmd = shlex.split(os.environ.get("SDD_AMBER", "sdd-amber")) + ["-C", args.project, "inbox", "add",
                                                                  "--text", args.text, "--kind", args.kind,
                                                                  "--source", args.source, "--json"]
    if args.areas:
        cmd += ["--areas", args.areas]
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    try:
        doc = json.loads(done.stdout)
    except ValueError:
        print("no JSON from sdd-amber: " + done.stderr.strip())
        return 2
    if done.returncode != 0:
        print("refused: " + doc["error"]["message"])
        return 1
    print("submitted " + doc["note"]["ref"])
    print("note " + doc["note"]["path"].split("/")[-1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
