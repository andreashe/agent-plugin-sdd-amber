#!/usr/bin/env python3
"""CI gate: fail when the blueprint is invalid or a feature is not done (recipe 5).

usage: ci-gate.py PROJECT_DIR
env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
exit:  0 valid and every feature done, 1 validation errors, 4 features not done, 2 cannot run
"""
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
        return 2, {}


def main():
    if len(sys.argv) != 2:
        print("usage: ci-gate.py PROJECT_DIR", file=sys.stderr)
        return 2
    project = sys.argv[1]
    code, doc = amber(project, "validate", "--json")
    if code not in (0, 1):
        print("validate could not run")
        return 2
    print("validate: %s (%d errors, %d warnings)" % (doc["result"], doc["counts"]["errors"], doc["counts"]["warnings"]))
    for issue in doc["errors"]:
        print("  error %s: %s" % (issue["code"], issue["message"]))
    if code == 1:
        return 1
    code, audit = amber(project, "audit", "status", "--json", "--open")
    if code != 0:
        print("audit status could not run")
        return 2
    open_features = audit["features"]
    if open_features:
        print("features: %d not done" % len(open_features))
        for feature in open_features:
            print('  %s "%s" (%s)' % (feature["event"], feature["title"], feature["status"]))
        return 4
    print("features: all done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
