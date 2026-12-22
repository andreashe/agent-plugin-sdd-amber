# Step 2 — red (tests of one area, per area)

**Who acts:** `sdd-amber:amber-test-writer` (model `tests`). One step per area in build order.

**Inputs from `next`:** `inputs.area`, `inputs.rules` (rule IDs that need a tagged test), `inputs.testDoubtFile`, `inputs.material` (files the user added for the rebuild).

**Task text for the agent:**
> Area `<inputs.area>`. Write behavior tests from the area's spec for every rule in `<inputs.rules>`, each test tagged with its rule ID with its rule ID in square brackets in the test name, e.g. `[fees-3]` (pattern `testRuleTagPattern` in `amber.json`); also tests for the area's golden cases and contracts. Test the software from the outside through the interfaces and module boundaries defined in `layers/tech`. The code does not exist yet: your tests must fail. A test that passes without code is invalid.
> Create or edit only files under `testPaths`; never change locked files (tests of earlier areas) — put shared helpers into new files. If a rule cannot be tested, say so in the result; do not invent a tag.
> `<inputs.material>` lists files the user added for this rebuild. Read those that concern this task. They add detail; the rules and `layers/tech` win over them.

**May read:** the area's spec, `Rationale`, `layers/tech`, existing tests. **Not** the old code. **May write:** unlocked files under `testPaths`, and `.amber/inbox/**`.

**Gate (CLI, the red proof):** every non-removed `Verify: test` rule and fixed requirement of the area has a tagged test; after `testCommand` no tagged test of this area passes (failing, erroring or a failed compile count as red); no tagged test of an earlier area that passed before fails now. On passing the CLI hashes the area's test files and appends them to `.amber/.lock-tests`.

**Result format:** short result block; hand `lastFailure` back verbatim on retries.
