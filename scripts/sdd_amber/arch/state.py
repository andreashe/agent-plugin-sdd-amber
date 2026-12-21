"""Comparison folders, IDs, ``state.json``, configured models and the next action of a comparison.

``state.json`` (schema ``sdd-amber/arch-state``) holds the step, so an interrupted comparison continues where it
stopped. Steps::

    design -> (arch metrics) -> judge -> (arch score) -> record -> (arch record) -> done
                    |                         |
                    +-> repair (once) -> ...  +-> third pass on disagreement (still "judge")
                    +-> blocked               +-> blocked (a pass rejected twice)

With only one viable variant ``arch metrics`` goes straight to ``record`` ("no real alternative").
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import jsonio
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

STEPS = ("design", "repair", "judge", "record", "done", "blocked")
ID_RE = re.compile(r"^A\d{5,}$")
ARCHITECT_AGENT = "sdd-amber:amber-architect"
JUDGE_AGENT = "sdd-amber:amber-judge"
RUBRIC = "${CLAUDE_PLUGIN_ROOT}/skills/architect/rubric.md"

# (criterion ID, amber.json weight key, title)
CRITERIA = [("K2", "coupling", "Coupling"), ("K3", "cohesion", "Cohesion"), ("K4", "complexity", "Complexity"),
            ("K5", "dependencies", "Dependency structure"), ("K6", "changeEffort", "Change effort"),
            ("K7", "testability", "Testability"), ("K8", "buildEffort", "Build effort")]
DEFAULT_WEIGHTS = {"coupling": 15, "cohesion": 15, "complexity": 15, "dependencies": 10, "changeEffort": 20,
                   "testability": 15, "buildEffort": 10}
DEFAULT_MODELS = {"architect": "opus", "judge": "sonnet"}
DEFAULT_MAX_VARIANTS = 3
DEFAULT_TIE_MARGIN = 0.25


class ArchError(Exception):
    """A request the CLI refuses. ``exit_code`` 1 = checked and refused, 2 = could not run."""

    def __init__(self, code: str, message: str, ref: Optional[str] = None, exit_code: int = 1) -> None:
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.ref = ref
        self.exit_code = exit_code


# --- folders and IDs ------------------------------------------------------------------------------------------

def comparisons_dir(bp: Blueprint) -> Path:
    return bp.layers_dir / "tech" / "comparisons"


def comparison_dir(bp: Blueprint, comparison_id: str) -> Path:
    return comparisons_dir(bp) / comparison_id


def list_ids(bp: Blueprint) -> List[str]:
    base = comparisons_dir(bp)
    if not base.is_dir():
        return []
    return sorted(p.name for p in base.iterdir() if p.is_dir() and ID_RE.match(p.name))


def next_id(bp: Blueprint) -> str:
    """``A<nnnnn>``: highest existing comparison folder + 1 (never reused)."""
    highest = max([int(name[1:]) for name in list_ids(bp)] or [0])
    return "A%05d" % (highest + 1)


# --- configuration ------------------------------------------------------------------------------------------

def _rebuild_models(bp: Blueprint) -> Dict[str, str]:
    """``architect`` / ``judge`` from the ``## Models`` section of ``.amber/rebuild.md`` (a rebuild target)."""
    path = bp.amber / "rebuild.md"
    found = {}  # type: Dict[str, str]
    if not path.is_file():
        return found
    section = ""
    for line in read_text_lf(path).split("\n"):
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        if section == "models":
            match = re.match(r"^\s*(architect|judge)\s*:\s*([a-z]+)\b", line)
            if match:
                found[match.group(1)] = match.group(2)
    return found


def models(bp: Blueprint) -> Dict[str, Any]:
    """The models to use: ``amber.json`` -> ``models``, overridden by ``rebuild.md`` in a rebuild target."""
    configured = bp.config.get("models") if isinstance(bp.config.get("models"), dict) else {}
    result = {}  # type: Dict[str, Any]
    for key, default in DEFAULT_MODELS.items():
        value = configured.get(key)
        result[key] = value if isinstance(value, str) and value else default
    rebuild = _rebuild_models(bp)
    result.update(rebuild)
    result["source"] = "rebuild.md" if rebuild else "amber.json"
    return result


def agent_model(alias: Optional[str]) -> Optional[str]:
    """The value for the Agent tool's ``model`` parameter (``None``: omit it, for ``inherit``)."""
    return None if not alias or alias == "inherit" else alias


def settings(bp: Blueprint) -> Dict[str, Any]:
    """``architecture`` settings with defaults: ``maxVariants``, ``tieMargin``, ``weights`` (checked)."""
    section = bp.config.get("architecture") if isinstance(bp.config.get("architecture"), dict) else {}
    max_variants = section.get("maxVariants", DEFAULT_MAX_VARIANTS)
    if not isinstance(max_variants, int) or isinstance(max_variants, bool) or not 1 <= max_variants <= 3:
        raise ArchError("config-architecture", "architecture.maxVariants must be 1, 2 or 3", exit_code=2)
    margin = section.get("tieMargin", DEFAULT_TIE_MARGIN)
    if not isinstance(margin, (int, float)) or isinstance(margin, bool) or margin < 0:
        raise ArchError("config-architecture", "architecture.tieMargin must be a non-negative number", exit_code=2)
    configured = section.get("weights") if isinstance(section.get("weights"), dict) else {}
    weights = {}  # type: Dict[str, int]
    for criterion, key, _ in CRITERIA:
        value = configured.get(key, DEFAULT_WEIGHTS[key])
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ArchError("config-architecture", "architecture.weights.%s must be a non-negative integer" % key,
                            exit_code=2)
        weights[criterion] = value
    if sum(weights.values()) == 0:
        raise ArchError("config-architecture", "architecture.weights must not all be 0", exit_code=2)
    return {"maxVariants": max_variants, "tieMargin": float(margin), "weights": weights}


# --- state.json -----------------------------------------------------------------------------------------------

STATE_ORDER = ["schema", "schemaVersion", "id", "topic", "areas", "rules", "trigger", "startedBy", "preference",
               "supersedes", "created", "updated", "step", "reason", "models", "repairUsed", "viable", "excluded",
               "rejections", "passes", "thirdPass", "scoring", "record", "inbox"]


def new_state(comparison_id: str, topic: str, areas: List[str], rules: List[str], trigger: Optional[str],
              started_by: str, preference: Optional[str], supersedes: List[str], model_info: Dict[str, Any],
              today: Optional[str] = None) -> Dict[str, Any]:
    now = jsonio.now_iso()
    return jsonio.document("arch-state", {
        "id": comparison_id, "topic": topic, "areas": areas, "rules": rules, "trigger": trigger,
        "startedBy": started_by, "preference": preference, "supersedes": supersedes,
        "created": today or date.today().isoformat(), "updated": now, "step": "design", "reason": None,
        "models": {"architect": model_info["architect"], "judge": model_info["judge"], "source": model_info["source"]},
        "repairUsed": False, "viable": [], "excluded": {}, "rejections": {}, "passes": [1, 2], "thirdPass": False,
        "scoring": None, "record": None, "inbox": None})


def state_path(bp: Blueprint, comparison_id: str) -> Path:
    return comparison_dir(bp, comparison_id) / "state.json"


def load_state(bp: Blueprint, comparison_id: str) -> Dict[str, Any]:
    if not ID_RE.match(comparison_id or ""):
        raise ArchError("usage", "a comparison ID looks like A00001, found %r" % comparison_id, exit_code=2)
    path = state_path(bp, comparison_id)
    if not comparison_dir(bp, comparison_id).is_dir():
        raise ArchError("unknown-comparison", "no comparison %s" % comparison_id, "comparison:" + comparison_id, 2)
    if not path.is_file():
        raise ArchError("arch-state", "comparison %s has no state.json" % comparison_id,
                        "comparison:" + comparison_id, 2)
    try:
        data = json.loads(read_text_lf(path))
    except ValueError as exc:
        raise ArchError("arch-state", "%s/state.json is not valid JSON: %s" % (comparison_id, exc),
                        "comparison:" + comparison_id, 2)
    if not isinstance(data, dict) or data.get("step") not in STEPS:
        raise ArchError("arch-state", "%s/state.json has no valid step" % comparison_id,
                        "comparison:" + comparison_id, 2)
    return data


def save_state(bp: Blueprint, state: Dict[str, Any]) -> str:
    """Write ``state.json`` atomically (fixed key order). Returns its path relative to the project root."""
    state["updated"] = jsonio.now_iso()
    path = state_path(bp, state["id"])
    atomic_write_text(path, jsonio.dumps(jsonio.order_keys(state, STATE_ORDER)))
    return bp.rel(path)


# --- judging order ------------------------------------------------------------------------------------------

def pass_order(viable: List[str], number: int) -> List[str]:
    """Pass 1: a, b, c; pass 2: reverse; pass 3: b, c, a (or b, a with two variants)."""
    ordered = sorted(viable)
    if number == 1:
        return ordered
    if number == 2:
        return list(reversed(ordered))
    if len(ordered) >= 3:
        return ordered[1:] + ordered[:1]
    return list(reversed(ordered))


def pass_model(state: Dict[str, Any], number: int) -> Optional[str]:
    """Judge model for passes 1-2, architect model for the third pass."""
    return state["models"]["architect" if number == 3 else "judge"]


def score_file(number: int) -> str:
    return "scores-%d.json" % number


# --- the next action (what the skill does now) -----------------------------------------------------------------

def next_action(bp: Blueprint, state: Dict[str, Any]) -> Dict[str, Any]:
    cid = state["id"]
    folder = comparison_dir(bp, cid)
    rel = bp.rel(folder)
    step = state["step"]
    if step in ("design", "repair"):
        action = {"action": step, "agent": ARCHITECT_AGENT, "model": agent_model(state["models"]["architect"]),
                  "mode": "comparison", "folder": rel, "writes": ["brief.md", "variant-a.json", "variant-b.json",
                                                                   "variant-c.json"],
                  "then": "sdd-amber arch metrics %s" % cid}  # type: Dict[str, Any]
        if step == "repair":
            action["problems"] = (state.get("reason") or "").split("\n")
        return action
    if step == "judge":
        pending = []
        for number in state["passes"]:
            if (folder / score_file(number)).is_file():
                continue
            pending.append({"pass": number, "agent": JUDGE_AGENT, "model": agent_model(pass_model(state, number)),
                            "order": pass_order(state["viable"], number), "output": score_file(number),
                            "inputs": [RUBRIC, rel + "/brief.md"] + [
                                "%s/variant-%s.json" % (rel, v) for v in pass_order(state["viable"], number)] + [
                                rel + "/metrics.json"],
                            "rerun": bool(state.get("rejections", {}).get(str(number)))})
        return {"action": "judge", "pending": pending, "folder": rel, "then": "sdd-amber arch score %s" % cid}
    if step == "record":
        return {"action": "record", "folder": rel, "then": "sdd-amber arch record %s" % cid}
    if step == "done":
        record = state.get("record") or {}
        return {"action": "done", "folder": rel, "winner": record.get("winner"), "decision": record.get("decision"),
                "decisionPath": record.get("decisionPath"), "event": record.get("event")}
    return {"action": "blocked", "folder": rel, "reason": state.get("reason"), "inbox": state.get("inbox")}


def summary_line(state: Dict[str, Any]) -> str:
    record = state.get("record") or {}
    extra = ""
    if state["step"] == "done":
        extra = " winner %s, decision %s" % (record.get("winner"), record.get("decision"))
    elif state["step"] == "blocked":
        extra = " (%s)" % (state.get("reason") or "").split("\n")[0]
    return "%s  %-7s %s%s" % (state["id"], state["step"], state.get("topic", ""), extra)


def read_json(path: Path) -> Tuple[Optional[Any], Optional[str]]:
    """``(data, None)`` or ``(None, error message)``."""
    try:
        return json.loads(read_text_lf(path)), None
    except (OSError, ValueError) as exc:
        return None, "%s is not valid JSON: %s" % (path.name, exc)
