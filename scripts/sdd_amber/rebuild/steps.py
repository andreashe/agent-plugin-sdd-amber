"""The step list of a rebuild (section 5.10.2), created from ``rebuild.md`` when the run starts.

``0 setup`` -> [``1 variants`` -> ``1 judge-1`` -> ``1 judge-2`` -> [``1 judge-3``]] -> ``1 architecture`` ->
[``1 pause``] -> ``1 skeleton`` -> per area ``2 red``, ``3 green`` -> ``4 refactor`` -> ``5 verify`` ->
[``6 review`` (-> ``6 fix <n>`` -> ``6 review <n+1>``)] -> ``7 docs`` -> ``done``.

Optional steps are always in the list (so the shape is the same for every rebuild) and start as ``skipped`` when
the configuration does not use them; ``judge-3`` is skipped at run time when the two passes agree. A failed
verification inserts a ``5 repair`` step (``repair: true``) before the next verification attempt.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sdd_amber import PLUGIN_ROOT
from sdd_amber.runs import engine

ARCHITECT = "sdd-amber:amber-architect"
JUDGE = "sdd-amber:amber-judge"
IMPLEMENTER = "sdd-amber:amber-implementer"
TEST_WRITER = "sdd-amber:amber-test-writer"
VERIFIER = "sdd-amber:amber-verifier"
REVIEWER = "sdd-amber:amber-reviewer"

# id -> (label, phase, agent, model key, instruction file)
DEFINITIONS = {
    "setup": ("0 setup", "setup", None, None, "setup.md"),
    "variants": ("1 variants", "arch-variants", ARCHITECT, "architect", "variants.md"),
    "judge-1": ("1 judge-1", "arch-judge", JUDGE, "judge", "judge.md"),
    "judge-2": ("1 judge-2", "arch-judge", JUDGE, "judge", "judge.md"),
    "judge-3": ("1 judge-3", "arch-judge", JUDGE, "architect", "judge.md"),
    "architecture": ("1 architecture", "architecture", ARCHITECT, "architect", "architecture.md"),
    "pause": ("1 pause", "pause", None, None, "pause.md"),
    "skeleton": ("1 skeleton", "skeleton", IMPLEMENTER, "implement", "skeleton.md"),
    "red": ("2 red", "red", TEST_WRITER, "tests", "red.md"),
    "green": ("3 green", "green", IMPLEMENTER, "implement", "green.md"),
    "refactor": ("4 refactor", "refactor", IMPLEMENTER, "implement", "refactor.md"),
    "verify": ("5 verify", "verify", VERIFIER, "verify", "verify.md"),
    "repair": ("5 repair", "verify", IMPLEMENTER, "implement", "repair.md"),
    "review": ("6 review", "review", REVIEWER, "review", "review.md"),
    "fix": ("6 fix", "review", IMPLEMENTER, "implement", "fix.md"),
    "docs": ("7 docs", "docs", IMPLEMENTER, "implement", "docs.md"),
    "done": ("done", "done", None, None, "done.md"),
}
COMPARISON_STEPS = ("variants", "judge-1", "judge-2", "judge-3")
INSTRUCTION_FILES = sorted(set(item[4] for item in DEFINITIONS.values()))
INSTRUCTION_DIR = "skills/rebuild/phases"


def step(step_id: str, area: Optional[str] = None, skipped: bool = False, round_no: Optional[int] = None
         ) -> Dict[str, Any]:
    label, phase, agent, model_key, instruction = DEFINITIONS[step_id]
    made = engine.make_step(step_id, label if round_no is None else "%s %d" % (label, round_no), phase, area, agent,
                            model_key, instruction, skipped, repair=step_id == "repair")
    if round_no is not None:    # steps added by the review loop
        made["round"] = round_no
    return made


def build(config: Dict[str, Any], comparison: bool) -> List[Dict[str, Any]]:
    """All steps of a rebuild from the JSON form of ``rebuild.md``."""
    options = config["options"]
    steps = [step("setup")]
    steps += [step(name, skipped=not comparison) for name in COMPARISON_STEPS]
    steps.append(step("architecture"))
    steps.append(step("pause", skipped=not options["pauseAfterArchitect"]))
    steps.append(step("skeleton"))
    for area in config["buildOrder"]:
        steps += [step("red", area), step("green", area)]
    steps += [step("refactor"), step("verify"), step("review", skipped=not options["reviewAtEnd"]), step("docs"),
              step("done")]
    return steps


def instruction_path(file_name: str) -> str:
    """Absolute path of a phase instruction file (``${CLAUDE_PLUGIN_ROOT}/skills/rebuild/phases/<file>``)."""
    return str(PLUGIN_ROOT / INSTRUCTION_DIR / file_name).replace("\\", "/")
