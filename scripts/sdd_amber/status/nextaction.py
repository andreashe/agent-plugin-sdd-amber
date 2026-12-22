"""The one ``nextAction`` of the project (section 8.6). Priority order (decision recorded in the blueprint):

1. update-plugin   the blueprint's format is newer than the plugin
2. run-migrate     the blueprint's format is older
3. fix-validation  validation errors exist
4. trust-commands  project commands are configured and not trusted
5. answer-questions  unanswered or invalid questions
6. fix-blocked     a run is blocked
7. resume-run      a run is paused or running
8. run-resolve     answered questions, unprocessed inbox items or a pending requests.md
9. run-rebuild     a rebuild is prepared (`rebuild import`) but not started: start it
10. run-implement  planned rules of a feature that is not done
11. none
"""
from __future__ import annotations

from typing import Any, Dict, Optional


def _action(who: str, what: str, command: Optional[str], ref: Optional[str], hint: Optional[str]) -> Dict[str, Any]:
    return {"who": who, "what": what, "command": command, "ref": ref, "hint": hint}


def next_action(data: Dict[str, Any]) -> Dict[str, Any]:
    if data["formatCheck"] == "too-new":
        return _action("user", "update-plugin", None, None, "The blueprint was written by a newer plugin: update the plugin.")
    if data["formatCheck"] == "needs-migrate":
        return _action("user", "run-migrate", "/sdd-amber:migrate", None, "The blueprint format is outdated: run migrate.")
    if data["errors"]:
        return _action("user", "fix-validation", "sdd-amber validate", None,
                       "Fix the %d validation error(s)." % len(data["errors"]))
    # a prepared rebuild records command trust itself in its architecture step (rebuild-18)
    if data["commandsConfigured"] and not data["trusted"] and not data["rebuildPrepared"]:
        return _action("user", "trust-commands", "sdd-amber trust", None,
                       "Review the project commands in amber.json, then run sdd-amber trust.")
    inbox = data["inbox"]
    if inbox["state"] == "needs-user":
        return _action("user", "answer-questions", "/sdd-amber:resolve", "file:.amber/inbox/questions.md",
                       "Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve.")
    for run in data["runs"]:
        if run["state"] == "blocked":
            return _action("user", "fix-blocked", "/sdd-amber:%s" % run["kind"], "file:.amber/progress.json",
                           "A %s run is blocked: %s" % (run["kind"], run.get("reason") or "see progress.json"))
    for run in data["runs"]:
        if run["state"] in ("paused", "running"):
            return _action("user", "resume-run", "/sdd-amber:%s" % run["kind"], "file:.amber/progress.json",
                           "Resume the %s run." % run["kind"])
    if inbox["state"] == "needs-resolve":
        return _action("user", "run-resolve", "/sdd-amber:resolve", "file:.amber/inbox/status.json",
                       "The inbox has items to process: run /sdd-amber:resolve.")
    if data["rebuildPrepared"]:
        return _action("user", "run-rebuild", "/sdd-amber:rebuild", "file:.amber/rebuild.md",
                       "The rebuild is prepared: run /sdd-amber:rebuild.")
    if data["features"]["open"]:
        planned = []
        for area in data["areas"]:
            if area["rules"]["planned"]:
                planned.append(area["id"])
        if planned:
            return _action("user", "run-implement", "/sdd-amber:implement", "file:.amber/audit/index.json",
                           "Features with planned rules exist: run /sdd-amber:implement.")
    return _action("none", "none", None, None, None)
