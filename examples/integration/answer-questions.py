#!/usr/bin/env python3
"""Show the open questions to a person and write the answers back (recipe 3).

usage: answer-questions.py PROJECT_DIR                    list the open questions
       answer-questions.py PROJECT_DIR --all              list every question, answered ones too
       answer-questions.py PROJECT_DIR --answers FILE     write the answers of FILE (format of answers-resolve)
env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
FILE example: {"schema": "sdd-amber/answers-resolve", "schemaVersion": 1,
               "answers": [{"question": "Q1", "keys": ["b"]}, {"question": "Q3", "text": "..."}]}
Each answer holds one of: keys (list of option keys, several for multi-select), none, text, other,
skip, drop. Texts must be single-line.
exit:  listing: 10 when questions wait for a person, 0 when not; answering: 0 written, 1 refused, 2 cannot run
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


def flags(answer):
    q = answer["question"]
    if "keys" in answer:
        return [q, "--select", ",".join(answer["keys"])]
    for name in ("none", "skip", "drop"):
        if answer.get(name):
            return [q, "--" + name]
    for name in ("text", "other"):
        if name in answer:
            return [q, "--" + name, answer[name].replace("\n", " ")]
    raise SystemExit("no answer given for " + q)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--answers")
    args = ap.parse_args()
    if args.answers:
        with open(args.answers, encoding="utf-8") as handle:
            answers = json.load(handle)["answers"]
        cli = []
        for answer in answers:
            cli += flags(answer)
        code, doc = amber(args.project, "inbox", "answer", *cli, "--json")
        if code != 0:
            print("refused: " + doc["error"]["message"])
            return 1 if code == 1 else 2
        print("answered %d question(s)" % len(doc["questions"]))
    code, doc = amber(args.project, "inbox", "status", "--json")
    if code not in (0, 10, 11):
        print("cannot read the inbox: " + doc["error"]["message"])
        return 2
    if args.answers:
        print("state=%s unanswered=%d" % (doc["state"], doc["counts"]["questionsUnanswered"]))
        return 0
    for q in doc["questions"]:
        if q["answerState"] == "answered" and not args.all:
            continue
        if q["answerState"] == "skipped" and not args.all:
            continue
        print("%s [%s] %s: %s" % (q["id"], q["area"], q["select"], q["title"]))
        for option in q["options"]:
            mark = " (suggested)" if option["key"] in q["suggested"] else ""
            print("   %s) %s%s" % (option["key"], option["label"], mark))
        if q["answer"] is not None:
            print("   answer: " + json.dumps(q["answer"], separators=(",", ":")))
    return 10 if doc["state"] == "needs-user" else 0


if __name__ == "__main__":
    sys.exit(main())
