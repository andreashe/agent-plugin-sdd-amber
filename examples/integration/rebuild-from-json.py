#!/usr/bin/env python3
"""Move a blueprint into a new project and prepare a rebuild there (recipe 6).

usage: rebuild-from-json.py PROJECT_DIR NEW_DIR [ANSWERS.json]
env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
Export in PROJECT_DIR, blueprint in NEW_DIR, copy export -> import, import. Without ANSWERS.json (schema
answers-rebuild-import) everything stays as it was. PROJECT_DIR only gets .amber/rebuild/export/. A NEW_DIR with
rules of its own is refused. The rebuild itself is a skill; this script only prints how to start it.
exit:  0 done, 1 refused by sdd-amber (the reason is printed), 2 cannot run
"""
import json
import os
import shlex
import shutil
import subprocess
import sys


def amber(project, *args):
    cmd = shlex.split(os.environ.get("SDD_AMBER", "sdd-amber")) + ["-C", project] + list(args) + ["--json"]
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    try:
        doc = json.loads(done.stdout)
    except ValueError:
        doc = {"error": {"message": done.stderr.strip() or "no JSON output"}}
    if done.returncode == 0:
        return doc
    print("refused: " + (doc["error"]["message"] if "error" in doc else doc["stop"]))
    for error in doc.get("errors") or []:
        print("  %s: %s" % (error.get("path"), error["message"]))
    sys.exit(1 if done.returncode == 1 else 2)


def main():
    if len(sys.argv) not in (3, 4):
        print("usage: rebuild-from-json.py PROJECT_DIR NEW_DIR [ANSWERS.json]", file=sys.stderr)
        return 2
    project, target = sys.argv[1], sys.argv[2]
    answers = ["--answers", os.path.abspath(sys.argv[3])] if len(sys.argv) == 4 else []
    exported = amber(project, "rebuild", "export")
    print("exported: " + exported["folder"])
    os.makedirs(target, exist_ok=True)
    amber(target, "init-blueprint")
    incoming = os.path.join(target, ".amber", "rebuild", "import")
    shutil.copytree(exported["path"], incoming, dirs_exist_ok=True)
    result = amber(target, "rebuild", "import", *answers)
    free = [name for name, value in result["layers"].items() if value == "free"]
    print("imported: %d rules to build, free layers: %s" % (result["toBuild"], ", ".join(free) or "none"))
    print("start: cd " + os.path.abspath(target) + ' && claude -p "/sdd-amber:rebuild"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
