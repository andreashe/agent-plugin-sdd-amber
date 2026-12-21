"""The ``run-step`` document and the text forms shared by ``rebuild`` and ``implement`` (sections 5.10.1, 5.12).

``rebuild`` and ``implement`` answer ``next``, ``advance``, ``pause``, ``resume`` (and ``implement start`` and
``abort``) with the same document; only the step list, the inputs of a step and the instruction folder differ.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from sdd_amber.machine import jsonio
from sdd_amber.runs import engine, live


def model_of(state: Dict[str, Any], step: Dict[str, Any]) -> Optional[str]:
    """The model alias for ``Agent(model=...)``; ``None`` (omit the parameter) for ``inherit``."""
    alias = (state.get("models") or {}).get(step.get("modelKey") or "")
    return None if alias in (None, "inherit") else alias


def base_body(kind: str, state: Dict[str, Any], command: str, inputs_of: Callable[[Dict[str, Any]], Dict[str, Any]],
              instruction_path: Callable[[str], str], gate: Any = None, gated: Optional[Dict[str, Any]] = None,
              changed: Optional[List[str]] = None) -> Dict[str, Any]:
    """The body of a ``run-step`` document (without the ``schema`` keys)."""
    step = engine.current_step(state)
    body = {"kind": kind, "command": command, "status": state["state"], "reason": state.get("reason")
            }  # type: Dict[str, Any]
    if step is not None and state["state"] != "done":
        body["step"] = {"n": step["n"], "total": len(state["steps"]), "id": step["id"], "label": step["label"],
                        "phase": step["phase"], "area": engine.area_id(step), "state": step["state"],
                        "attempt": int(step.get("failures") or 0) + 1, "maxAttempts": state["maxAttempts"]}
        body["agent"] = step.get("agent")
        body["model"] = model_of(state, step)
        body["modelAlias"] = (state.get("models") or {}).get(step.get("modelKey") or "")
        body["instructionFile"] = step.get("instruction")
        body["instruction"] = instruction_path(step["instruction"]) if step.get("instruction") else None
        body["lastFailure"] = step.get("lastFailure")
        body["inputs"] = inputs_of(step)
    else:
        body.update({"step": None, "agent": None, "model": None, "modelAlias": None, "instructionFile": None,
                     "instruction": None, "lastFailure": None, "inputs": {}})
    if gate is not None and gated is not None:
        body["gate"] = {"step": gated["label"], "area": engine.area_id(gated), "passed": gate.passed,
                        "failure": gate.failure or None, "data": gate.data}
    else:
        body["gate"] = None
    body["result"] = state.get("result") if isinstance(state.get("result"), str) else None
    body["report"] = state.get("report")
    body["progress"] = {"steps": live.step_percent(state), "rules": state["progress"]["done"],
                        "rulesTotal": state["progress"]["total"]}
    body["changed"] = sorted(set(changed or []))
    running = state["state"] == "running"
    body["then"] = ("sdd-amber %s advance" % kind if running and step is not None and step.get("agent")
                    else ("sdd-amber %s next" % kind if running else None))
    return body


def document(body: Dict[str, Any]) -> Dict[str, Any]:
    return jsonio.document("run-step", body)


def step_text(doc: Dict[str, Any]) -> str:
    lines = []  # type: List[str]
    gate = doc.get("gate")
    if gate:
        lines.append("gate %s%s: %s" % (gate["step"], (" (%s)" % gate["area"]) if gate.get("area") else "",
                                        "passed" if gate["passed"] else "FAILED"))
        if gate.get("failure"):
            lines += ["  " + line for line in gate["failure"].split("\n")]
    lines.append("%s %s%s" % (doc["kind"], doc["status"], (": " + doc["reason"]) if doc.get("reason") else ""))
    step = doc.get("step")
    if step:
        lines.append("step %d/%d %s%s, attempt %d of %d" % (step["n"], step["total"], step["label"], (
            " (%s)" % step["area"]) if step.get("area") else "", step["attempt"], step["maxAttempts"]))
        if doc.get("agent"):
            lines.append("agent %s, model %s" % (doc["agent"], doc.get("model") or "(omit: inherit)"))
        if doc.get("instruction"):
            lines.append("instructions: %s" % doc["instruction"])
        if doc.get("lastFailure") and not gate:
            lines.append("last gate failure:")
            lines += ["  " + line for line in doc["lastFailure"].split("\n")]
    if doc.get("result"):
        lines.append("verification: %s (%s)" % (doc["result"], doc.get("report")))
    if doc.get("then"):
        lines.append("then: %s" % doc["then"])
    return "\n".join(lines)


def status_text(kind: str, doc: Dict[str, Any]) -> str:
    run, counts = doc["run"], doc["counts"]
    current = doc.get("current") or {}
    lines = ["%s %s%s%s" % (kind, run["state"], (": " + run["reason"]) if run.get("reason") else "",
                            "  (STALLED: no update for longer than expected)" if doc.get("stalled") else ""),
             "steps %d/%d (%d%%), rules %d/%d done (%d blocked), areas %d/%d done (%d blocked)" % (
                 counts["steps"]["done"], counts["steps"]["total"], doc["percent"]["steps"],
                 counts["rules"]["done"], counts["rules"]["total"], counts["rules"]["blocked"],
                 counts["areas"]["done"], counts["areas"]["total"], counts["areas"]["blocked"])]
    if current:
        lines.append("current: step %d, phase %s%s, attempt %d" % (
            current["step"], current["phase"], (", " + current["area"]["ref"]) if current.get("area") else "",
            current["attempt"]))
    if counts.get("assumptions"):
        lines.append("assumptions recorded: %d" % counts["assumptions"])
    if doc.get("estimate"):
        lines.append("estimate: about %d min left (%s confidence; %s)" % (
            doc["estimate"]["remainingSeconds"] // 60, doc["estimate"]["confidence"], doc["estimate"]["basis"]))
    return "\n".join(lines)
