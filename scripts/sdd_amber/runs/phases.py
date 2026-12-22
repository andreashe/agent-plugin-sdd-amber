"""The fixed phase IDs of ``progress.json`` (section 8.6.1, rebuild-F3). The same list in every project."""
from __future__ import annotations

PHASES = ("setup", "arch-variants", "arch-judge", "architecture", "pause", "skeleton", "red", "green", "promote",
          "refactor", "verify", "review", "docs", "done")

# Phases a kind of run can use; every other phase is listed as ``skipped`` for that kind.
USED_BY = {
    "rebuild": ("setup", "arch-variants", "arch-judge", "architecture", "pause", "skeleton", "red", "green",
                "refactor", "verify", "review", "docs", "done"),
    "implement": ("setup", "arch-variants", "red", "green", "promote", "verify", "docs", "review", "refactor", "done"),
}

# Phases whose steps belong to an area (``phases[].areas`` in progress.json).
AREA_PHASES = ("red", "green", "promote")

RUN_STATES = ("running", "paused", "blocked", "done", "aborted")
STEP_STATES = ("pending", "running", "done", "failed", "blocked", "skipped")
FINISHED_STEP_STATES = ("done", "skipped", "blocked")
RULE_STATES = ("planned", "red", "done", "blocked")
