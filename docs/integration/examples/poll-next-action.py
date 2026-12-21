#!/usr/bin/env python3
"""Keep a project moving: read nextAction, act on it, repeat (recipe 1).

usage: poll-next-action.py PROJECT_DIR [--max-iterations N] [--interval SECONDS]
                           [--dry-run] [--implement]
env:   SDD_AMBER  the sdd-amber command (default: sdd-amber), may hold several words
       CLAUDE     the claude command (default: claude)
exit:  0 nothing left to do (or --dry-run printed the next step)
       10 a human has to act   3 --max-iterations reached   1 a headless run failed
       2 cannot run (no blueprint, bad arguments)
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
import time

HUMAN = {"answer-questions", "fix-blocked", "fix-validation", "run-migrate",
         "update-plugin", "trust-commands"}
ALLOWED = "Bash(sdd-amber *),Edit,Write,Read,Glob,Grep,Agent"


def amber(project, *args):
    cmd = shlex.split(os.environ.get("SDD_AMBER", "sdd-amber")) + ["-C", project] + list(args)
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--max-iterations", type=int, default=10)
    ap.add_argument("--interval", type=float, default=30)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--implement", action="store_true", help="also start implement runs unattended")
    args = ap.parse_args()
    for i in range(1, args.max_iterations + 1):
        code, out = amber(args.project, "status", "--json")
        if code != 0:
            print("cannot read the status: " + out.strip())
            return 2
        action = json.loads(out)["nextAction"]
        what = action["what"]
        if what == "none":
            print("[%d] nextAction=none: nothing to do" % i)
            return 0
        if what in HUMAN or (what == "run-implement" and not args.implement):
            print("[%d] nextAction=%s: a human is needed: %s" % (i, what, action.get("hint", "")))
            return 10
        if what == "resume-run" and json.loads(out)["runs"][0]["state"] == "running":
            print("[%d] nextAction=%s: a run is in progress, waiting" % (i, what))
            if i < args.max_iterations:
                time.sleep(args.interval)
            continue
        command = shlex.split(os.environ.get("CLAUDE", "claude")) + ["-p", action["command"], "--output-format", "json",
                                                                 "--permission-mode", "dontAsk", "--allowedTools", ALLOWED]
        if args.dry_run:
            print("[%d] nextAction=%s: would run: %s" % (i, what, " ".join(shlex.quote(c) for c in command)))
            return 0
        print("[%d] nextAction=%s: running %s" % (i, what, action["command"]))
        env = dict(os.environ, CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS="0")
        done = subprocess.run(command, cwd=args.project, env=env, capture_output=True, text=True, encoding="utf-8")
        try:
            reply = json.loads(done.stdout)
        except ValueError:
            reply = {"is_error": True, "result": done.stdout[-300:]}
        if done.returncode != 0 or reply.get("is_error"):
            print("[%d] the headless run failed: %s" % (i, str(reply.get("result"))[:300]))
            return 1
        skill = action["command"].split(":")[-1]
        path = os.path.join(args.project, ".amber", ".state", "last-run", skill + ".json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                last = json.load(handle)
            print("[%d] %s finished: %s - %s" % (i, skill, last["result"], last["summary"]))
        time.sleep(args.interval)
    print("iteration limit reached")
    return 3


if __name__ == "__main__":
    sys.exit(main())
