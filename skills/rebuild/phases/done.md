# Step done (CLI only, no agent)

**Who acts:** `sdd-amber rebuild next` itself. It creates the `rebuild` audit event (source path and version, layer choices, models, verification result, link to the report), removes `.amber/.lock-tests`, sets the status to `done` and keeps `rebuild-state.json`, `rebuild-progress.md` and `rebuild-verdicts.json` as a record.

**Orchestrator:** `next` returns `status: done`. Do the "Finish → done" part of SKILL.md: state `result` (`passed`, `passed-with-unverified`, `failed` never reaches done), the `report` path, blocked areas and test doubts, the number of assumptions in `inbox/rebuild-assumptions-<date>.md`. Tell the user to run `/sdd-amber:resolve` for the assumptions and findings. `sdd-amber rebuild clean` moves the runtime files to `inbox/archive/<date>/` when they are no longer needed.

**Gate:** none. **Inputs:** none.
