"""The step list of an implement run (section 5.12).

``0 setup`` (carried out by ``start``) -> per area in dependency order ``2 red`` -> ``3 green`` -> ``4 promote`` ->
``5 docs`` -> ``done``. With two areas that are 9 steps, the example of section 8.6.1. ``promote`` and ``done`` are
carried out by the CLI itself (``next``); the others name an agent.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sdd_amber import PLUGIN_ROOT
from sdd_amber.runs import engine

IMPLEMENTER = "sdd-amber:amber-implementer"
TEST_WRITER = "sdd-amber:amber-test-writer"

# id -> (label, phase, agent, model key, instruction file)
DEFINITIONS = {
    "setup": ("0 setup", "setup", None, None, None),
    "red": ("2 red", "red", TEST_WRITER, "tests", "red.md"),
    "green": ("3 green", "green", IMPLEMENTER, "implement", "green.md"),
    "promote": ("4 promote", "promote", None, None, None),
    "docs": ("5 docs", "docs", IMPLEMENTER, "implement", "docs.md"),
    "done": ("done", "done", None, None, None),
}
INSTRUCTION_FILES = ["docs.md", "green.md", "red.md"]
INSTRUCTION_DIR = "skills/implement/steps"


def step(step_id: str, area: Optional[str] = None) -> Dict[str, Any]:
    label, phase, agent, model_key, instruction = DEFINITIONS[step_id]
    return engine.make_step(step_id, label, phase, area, agent, model_key, instruction)


def build(areas: List[str]) -> List[Dict[str, Any]]:
    steps = [step("setup")]
    for area in areas:
        steps += [step("red", area), step("green", area), step("promote", area)]
    steps += [step("docs"), step("done")]
    return steps


def instruction_path(file_name: str) -> str:
    """Absolute path of a step instruction file (``${CLAUDE_PLUGIN_ROOT}/skills/implement/steps/<file>``)."""
    return str(PLUGIN_ROOT / INSTRUCTION_DIR / file_name).replace("\\", "/")
