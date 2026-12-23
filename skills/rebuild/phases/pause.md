# Step 1 — pause (after architecture; CLI only, no agent)

**Who acts:** nobody. `sdd-amber rebuild next` itself sets the run to `paused` when `pause-after-architect: yes`. The step is `skipped` otherwise.

**Orchestrator:** `next` returns `status: paused` with `summary`. Say first that the software is not built yet and that `/sdd-amber:rebuild` builds it. Then present the summary (see "Finish" in SKILL.md): chosen technology rules and decisions (`summary.technology`, `summary.decisions` with paths), module mapping (`summary.areaPaths`), configured commands (`summary.commands`), test report and protected paths, and the data migration plan as described in the decision records. This is the only time the orchestrator communicates a result to the user in the middle of the run; it asks no question with the question tool.

**User:** reviews or changes the decisions in `.amber/layers/tech/`, then starts `/sdd-amber:rebuild` again. The `rebuild resume` at the start of the skill closes the pause and the run continues with the skeleton.

**Gate:** none. **Result:** the run stays `paused` until resumed.
