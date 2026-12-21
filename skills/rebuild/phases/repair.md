# Step 5 — repair (after a failed verification)

**Who acts:** `sdd-amber:amber-implementer` (model `implement`). The CLI inserts this step before the next verify attempt.

**Inputs from `next`:** `inputs.failures` (the failed checks of the verification), `inputs.report` (the report file).

**Task text for the agent:**
> The verification failed: `<inputs.failures>`. Details are in `<inputs.report>`. Fix the code (and the project files) so that these checks pass. Do not touch tests, locked files, protected configuration or the blueprint. If a failure can only be fixed by changing a test or the blueprint, write an inbox item (`.amber/inbox/rebuild-test-doubt-<area>.md` or `rebuild-repair-<date>.md`) and leave it.

**May read:** the project, the blueprint, the report. **Not** the old code. **May write:** like `green`: the project outside tests and protected paths; `.amber/inbox/**`.

**Gate (CLI):** ticked rules still pass, no regression, fingerprints and protected hashes unchanged; the CLI ticks newly passing rules. Then `verify` runs again.

**Result format:** short result block listing what was fixed.
