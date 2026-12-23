# Step 1 — skeleton (empty project)

**Who acts:** `sdd-amber:amber-implementer` (model `implement`).

**Inputs from `next`:** `inputs.material` (files the user added for the rebuild). The agent reads `layers/tech` and `amber.json` itself.

**Task text for the agent:**
> Create the empty project skeleton for the technology in `layers/tech`: build files, dependencies, the test runner producing the JUnit report at `testReport.path`, lint and format tooling, the golden adapter and API export entry points as stubs at the paths of `areaPaths`. No domain logic. Make `testCommand` run (an exit code for "no tests" is irrelevant) and write a parseable JUnit file.
> `<inputs.material>` lists files the user added for this rebuild. Read those that concern this task. They add detail; the rules and `layers/tech` win over them.

**May read:** the project and the blueprint, **not** the old code. **May write:** the project, except `testPaths` content, locked tests and the blueprint (only `.amber/inbox/**`). The `rebuild.protectedPaths` files (test runner and its configuration) are written **now**: the guard allows them only in this step; from its end on they are protected.

**Gate (CLI):** runs `testCommand`; a parseable JUnit report must exist at the configured path (exit code ignored). On passing, the CLI stores hashes of the `protectedPaths` files and of the test-related keys of `amber.json`; from now on they cannot be changed.

**Result format:** short result block (files created, how to run the tests).
