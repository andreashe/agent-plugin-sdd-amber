"""The step list of an implement run (section 5.12).

``0 setup`` (carried out by ``start``) -> per area in dependency order ``2 red`` -> ``3 green`` -> ``4 promote`` ->
[``tools``] -> ``5 docs`` -> ``6 review 1`` [-> ``7 fix 1`` -> ``6 review 2`` ...] -> ``done``. The review loop (D00116) adds a fix and
another review only while the reviewer reports new findings and rounds are left (``implement.reviewRounds``).
With ``implement.testStrength.enabled`` a ``strength`` step follows, and ``strengthen`` when a test is weak. With two areas that are 9 steps, the example of section 8.6.1. ``promote`` and ``done`` are
carried out by the CLI itself (``next``); the others name an agent.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sdd_amber import PLUGIN_ROOT
from sdd_amber.runs import engine

IMPLEMENTER = "sdd-amber:amber-implementer"
TEST_WRITER = "sdd-amber:amber-test-writer"
REVIEWER = "sdd-amber:amber-reviewer"
DEFAULT_REVIEW_ROUNDS = 2

# id -> (label, phase, agent, model key, instruction file)
DEFINITIONS = {
    "setup": ("0 setup", "setup", None, None, None),
    "red": ("2 red", "red", TEST_WRITER, "tests", "red.md"),
    "green": ("3 green", "green", IMPLEMENTER, "implement", "green.md"),
    "promote": ("4 promote", "promote", None, None, None),
    "tools": ("tools", "verify", IMPLEMENTER, "implement", "tools.md"),
    "docs": ("5 docs", "docs", IMPLEMENTER, "implement", "docs.md"),
    "review": ("6 review", "review", REVIEWER, "review", "review.md"),
    "fix": ("7 fix", "refactor", IMPLEMENTER, "implement", "fix.md"),
    "strength": ("strength", "verify", None, None, None),
    "strengthen": ("strengthen", "red", TEST_WRITER, "tests", "strengthen.md"),
    "done": ("done", "done", None, None, None),
}
INSTRUCTION_FILES = ["docs.md", "fix.md", "green.md", "red.md", "review.md", "strengthen.md", "tools.md"]
INSTRUCTION_DIR = "skills/implement/steps"


def step(step_id: str, area: Optional[str] = None, round_no: Optional[int] = None) -> Dict[str, Any]:
    label, phase, agent, model_key, instruction = DEFINITIONS[step_id]
    made = engine.make_step(step_id, label if round_no is None else "%s %d" % (label, round_no), phase, area, agent,
                            model_key, instruction)
    if round_no is not None:
        made["round"] = round_no
    return made


def review_rounds(config: Dict[str, Any]) -> int:
    """``amber.json`` -> ``implement.reviewRounds`` (default 2; 0 switches the review loop off)."""
    section = config.get("implement") if isinstance(config.get("implement"), dict) else {}
    value = section.get("reviewRounds", DEFAULT_REVIEW_ROUNDS)
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 5 else DEFAULT_REVIEW_ROUNDS


def build(areas: List[str], rounds: int = DEFAULT_REVIEW_ROUNDS, tools: bool = False,
          strength: bool = False) -> List[Dict[str, Any]]:
    steps = [step("setup")]
    for area in areas:
        steps += [step("red", area), step("green", area), step("promote", area)]
    if tools:  # pending preset setup (D00118): install the tools, lint the whole project
        steps.append(step("tools"))
    steps.append(step("docs"))
    if rounds > 0:
        steps.append(step("review", round_no=1))
        if strength:  # needs the places the reviewer names (implement-33)
            steps.append(step("strength"))
    steps.append(step("done"))
    return steps


def instruction_path(file_name: str) -> str:
    """Absolute path of a step instruction file (``${CLAUDE_PLUGIN_ROOT}/skills/implement/steps/<file>``)."""
    return str(PLUGIN_ROOT / INSTRUCTION_DIR / file_name).replace("\\", "/")
