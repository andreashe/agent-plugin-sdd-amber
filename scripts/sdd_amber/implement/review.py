"""The review loop at the end of an implement run (D00116) and of a rebuild (after ``5 verify``, rebuild-57).

After ``5 docs`` a fresh reviewer agent checks the work of the run and writes its findings as JSON to
``.amber/.state/review/<run id>/round-<n>.json`` (never to the inbox: nothing there is for the user to answer). The CLI
reads the file in the gate of ``6 review <n>``:

- every finding gets a fingerprint (rule, file and the first words of the problem); a finding is **sent to a fix at most
  once**: a fingerprint that comes back in a later round is not sent again, it stays unresolved;
- findings of severity ``high`` or ``medium`` that were never sent are fixed in ``7 fix <n>``, followed by
  ``6 review <n+1>``, while rounds are left (``implement.reviewRounds``, default 2);
- ``low`` findings are only recorded.

When the run ends, what is still open becomes one decision record with status ``shortcut`` (known debt, ``Origin: ai``)
that lists the findings; the audit stays the record of what was asked for, the decision index the record of what was
decided and left open. Every number is in ``state["review"]`` and shown in ``progress.json`` (``counts.review``).
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SEVERITIES = ("high", "medium", "low")
ACTIONABLE = ("high", "medium")


def new_state(run_id: str, rounds: int) -> Dict[str, Any]:
    return {"round": 0, "maxRounds": rounds, "dir": ".amber/.state/review/%s" % run_id, "attempted": {},
            "open": [], "sent": [], "fixed": 0, "unresolved": [], "low": [], "decision": None}


def findings_file(review: Dict[str, Any], round_no: int) -> str:
    return "%s/round-%d.json" % (review["dir"], round_no)


def fingerprint(finding: Dict[str, Any]) -> str:
    words = re.sub(r"[^a-z0-9 ]+", " ", str(finding.get("problem", "")).lower()).split()[:12]
    key = "%s|%s|%s" % (finding.get("rule") or "", (finding.get("file") or "").replace("\\", "/"), " ".join(words))
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def load(root: Path, rel: str) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
    """Read and check a findings file. Returns ``(findings, None)`` or ``(None, problem)``."""
    path = Path(root) / rel
    if not path.is_file():
        return None, "the reviewer wrote no findings file %s" % rel
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, "%s is not valid JSON: %s" % (rel, exc)
    items = data.get("findings") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return None, '%s must be an object {"findings": [...]}' % rel
    found = []  # type: List[Dict[str, Any]]
    for number, item in enumerate(items, 1):
        if not isinstance(item, dict) or not str(item.get("problem", "")).strip():
            return None, "finding %d of %s has no problem text" % (number, rel)
        severity = str(item.get("severity", "")).lower()
        if severity not in SEVERITIES:
            return None, "finding %d of %s: severity must be high, medium or low" % (number, rel)
        clean = {"id": str(item.get("id") or "F%d" % number), "severity": severity,
                 "problem": str(item["problem"]).strip(), "rule": item.get("rule") or None,
                 "file": item.get("file") or None, "line": item.get("line") if isinstance(item.get("line"), int)
                 else None, "fix": str(item.get("fix") or "").strip() or None}
        clean["fingerprint"] = fingerprint(clean)
        found.append(clean)
    return found, None


def after_review(review: Dict[str, Any], round_no: int, findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort the findings of round ``round_no``. Returns the findings to fix now (empty: the loop ends)."""
    review["round"] = round_no
    attempted = review["attempted"]
    new, repeated = [], []
    for item in findings:
        if item["severity"] not in ACTIONABLE:
            if item["fingerprint"] not in {low["fingerprint"] for low in review["low"]}:
                review["low"].append(item)
        elif item["fingerprint"] in attempted:
            repeated.append(item)
        else:
            new.append(item)
    known = {item["fingerprint"] for item in review["unresolved"]}
    for item in repeated:
        if item["fingerprint"] not in known:
            item["reason"] = "still reported after the fix of round %d" % attempted[item["fingerprint"]]
            review["unresolved"].append(item)
            known.add(item["fingerprint"])
    if new and round_no >= review["maxRounds"]:
        for item in new:
            item["reason"] = "found in the last review round (%d of %d)" % (round_no, review["maxRounds"])
            review["unresolved"].append(item)
        new = []
    for item in new:
        attempted[item["fingerprint"]] = round_no
    review.setdefault("sent", []).extend(new)
    review["open"] = new
    return new


def continue_loop(state: Dict[str, Any], step: Dict[str, Any], make_step: Any) -> None:
    """After a passed step: a review with findings to fix is followed by a fix and the next review."""
    from sdd_amber.runs import engine
    review = state["review"]
    if step["id"] == "review" and review["open"]:
        round_no = int(step.get("round") or 1)
        engine.insert_before_current(state, make_step("review", round_no=round_no + 1))
        engine.insert_before_current(state, make_step("fix", round_no=round_no))
    elif step["id"] == "fix":
        fix_passed(review)


def skip_failed(state: Dict[str, Any], step: Dict[str, Any]) -> None:
    """A review that cannot finish ends the loop; it never blocks the run (the code is green)."""
    from sdd_amber.runs import engine
    give_up(state["review"], "the review of round %s could not be completed" % (step.get("round") or 1))
    state["blocked"] = [b for b in state.get("blocked") or [] if b.get("ref") != "step:%s" % step["label"]]
    step["state"] = "skipped"
    engine.continue_after_block(state)


def fix_passed(review: Dict[str, Any]) -> None:
    review["fixed"] = int(review["fixed"]) + len(review["open"])
    review["open"] = []


def give_up(review: Dict[str, Any], reason: str) -> None:
    """The review or the fix could not finish: the open findings stay unresolved, the loop ends."""
    for item in review["open"]:
        item["reason"] = reason
        review["unresolved"].append(item)
    review["open"] = []
    review["stopped"] = reason


def counts(review: Optional[Dict[str, Any]]) -> Optional[Dict[str, int]]:
    if not review:
        return None
    return {"round": int(review["round"]), "maxRounds": int(review["maxRounds"]), "open": len(review["open"]),
            "fixed": int(review["fixed"]), "unresolved": len(review["unresolved"])}


def record_unresolved(bp: Any, review: Dict[str, Any], run_id: str, rule_ids: List[str],
                      kind: str = "implement") -> List[str]:
    """Write the unresolved findings as one ``shortcut`` decision. Returns the changed files."""
    if not review or not review["unresolved"]:
        return []
    from sdd_amber.blueprint.decision_ops import DecisionError, new_decision
    from sdd_amber.runs import clock
    entries = bp.entry_map()
    named = sorted({item["rule"] for item in review["unresolved"] if item.get("rule") in entries})
    rules = named or [r for r in rule_ids if r in entries][:1]
    if not rules:
        return []
    try:
        path, changed = new_decision(bp, None, "Open review findings after %s run %s" % (kind, run_id), origin="ai",
                                     status="shortcut", rules=rules, today=clock.today())
    except DecisionError:
        return []
    lines = []
    for item in review["unresolved"]:
        where = ", ".join(x for x in (item.get("rule"), item.get("file") and "%s%s" % (
            item["file"], ":%d" % item["line"] if item.get("line") else "")) if x)
        lines.append("- **%s** (%s%s): %s%s" % (item["id"], item["severity"], ", " + where if where else "",
                                               item["problem"], " Suggested fix: %s" % item["fix"] if item.get("fix")
                                               else ""))
        lines.append("  Why open: %s." % item.get("reason", "not fixed"))
    text = path.read_text(encoding="utf-8")
    text = text.replace("## Context\n\n", "## Context\n\nThe automatic review at the end of %s run %s reported "
                        "findings that the run did not resolve. Each finding was sent to a fix at most once (no "
                        "endless loop).\n\n" % (kind, run_id), 1)
    text = text.replace("## Decision\n\n", "## Decision\n\nThe run ended with these findings open (known debt):\n\n%s\n\n"
                        % "\n".join(lines), 1)
    text = text.replace("## Consequences\n\n", "## Consequences\n\nThe implemented rules pass their tests. A finding "
                        "that matters is turned into a wish in `.amber/inbox/requests.md`, or fixed by hand.\n\n", 1)
    from sdd_amber.platform.fsio import atomic_write_text
    atomic_write_text(path, text)
    review["decision"] = path.name.split("-", 1)[0]
    return list(changed)


def promote_reviewed(bp: Any, state: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, str]]]:
    """Promote the planned ``Verify: review`` rules of the run that the review checked and that no open finding
    names (implement-26). Returns ``({"rules": promoted, "changed": files}, [{"rule", "reason"} kept planned])``.

    Nothing is promoted when no review round finished or the loop stopped early (no evidence)."""
    review = state.get("review") or {}
    candidates = sorted(state.get("reviewRules") or {})
    empty = {"rules": [], "changed": []}  # type: Dict[str, Any]
    if not candidates:
        return empty, []
    if not review or int(review.get("round") or 0) < 1 or review.get("stopped"):
        why = review.get("stopped") or "no review round finished"
        return empty, [{"rule": r, "reason": why} for r in candidates]
    named = {}  # type: Dict[str, str]
    for item in list(review.get("unresolved") or []) + list(review.get("open") or []):
        if item.get("rule"):
            named.setdefault(item["rule"], "open review finding %s: %s" % (item.get("id"), item.get("problem")))
    entries = bp.entry_map()
    selected = [entries[r] for r in candidates if r in entries and entries[r].status == "planned" and r not in named]
    kept = [{"rule": r, "reason": named[r]} for r in candidates if r in named]
    if not selected:
        return empty, kept
    from sdd_amber.blueprint import index as index_mod
    from sdd_amber.blueprint.model import Blueprint
    from sdd_amber.cli import promote as promote_mod
    result = promote_mod.promote(bp, selected, True)
    changed = list(result.changed)
    if result.promoted:
        changed += [p for p in index_mod.regenerate(Blueprint(bp.root)) if p not in changed]
    for rule_id in result.promoted:
        state["reviewRules"][rule_id] = "done"
    for rule_id in named:
        if rule_id in state["reviewRules"]:
            state["reviewRules"][rule_id] = "open"
    return {"rules": list(result.promoted), "changed": changed}, kept
