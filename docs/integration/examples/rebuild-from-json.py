#!/usr/bin/env python3
"""Configure a rebuild from a JSON file and prepare its target (recipe 6).

usage: rebuild-from-json.py PROJECT_DIR CONFIG.json [--scaffold]
env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
Writes .amber/rebuild.md (`rebuild config --from`). With --scaffold it also creates the target folder
(`rebuild scaffold`), which is where "options.target" of CONFIG points: use a relative path next to the
project, and run this against a copy while you are trying it out. The rebuild itself is a skill and is
started by hand or headless in the target (see headless-skills.md); this script only prints the command.
exit:  0 done, 1 refused by sdd-amber (the error is printed), 2 cannot run
"""
import argparse
import json
import os
import shlex
import subprocess
import sys


def amber(project, *args):
    cmd = shlex.split(os.environ.get("SDD_AMBER", "sdd-amber")) + ["-C", project] + list(args)
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    try:
        return done.returncode, json.loads(done.stdout)
    except ValueError:
        return 2, {"error": {"message": done.stderr.strip() or "no JSON output"}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("config")
    ap.add_argument("--scaffold", action="store_true")
    args = ap.parse_args()
    code, doc = amber(args.project, "rebuild", "config", "--from", os.path.abspath(args.config), "--json")
    if code != 0:
        print("refused: " + doc["error"]["message"])
        return 1 if code == 1 else 2
    print("rebuild.md written: " + ", ".join(doc["changed"]))
    print("preconditions: " + doc["preconditions"]["result"])
    print("target: " + doc["options"]["target"])
    if args.scaffold:
        code, doc = amber(args.project, "rebuild", "scaffold", "--json")
        if code != 0:
            print("refused: " + doc["error"]["message"])
            return 1 if code == 1 else 2
        print("scaffolded: " + doc["target"])
        print("start: cd " + doc["target"] + ' && claude -p "/sdd-amber:rebuild"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
