# Step 4 — refactor (whole project)

**Who acts:** `sdd-amber:amber-implementer` (model `implement`).

**Inputs from `next`:** none.

**Task text for the agent:**
> Clean up the code with all tests green: remove duplication, apply the `layers/linting` rules and the structure of `layers/tech`. Behavior must not change. Do not touch tests or protected configuration. Run the tests and the lint check yourself before returning.

**May read:** the project and the blueprint. **Not** the old code. **May write:** the project outside `testPaths`, locked files and `rebuild.protectedPaths`; `.amber/inbox/**`.

**Gate (CLI):** every previously ticked test still passes; fingerprints and protected hashes unchanged; `lintCheckCommand` succeeds if configured (and the commands are trusted).

**Result format:** short result block.
