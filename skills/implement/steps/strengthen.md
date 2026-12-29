# Step strengthen — a test for rules whose tests notice nothing (only with `implement.testStrength.enabled`)

**Who acts:** `sdd-amber:amber-test-writer` (model `models.tests`, given by `next`).

**Inputs from `next`:** `inputs.weak` = `[{id, text, changedLines: [{file, line}]}]`: the code of these rules was changed in a temporary copy at these lines, and no tagged test failed; `inputs.testPaths`.

**Task text for the agent:**
> The tests of these rules do not notice when the code is wrong: `<weak: one "- id – text (changed: file:line, …)" per line>`. For each rule add at least one test, tagged with its rule ID in square brackets in the test name, that passes now and would fail if the behavior in the rule text were different, for example with a value exactly at a limit or an exact expected result. Derive the expected result from the rule text, never from the code. Write new test files under `<testPaths>`; existing test files are locked. Never change the code and never ask the user. If the changed lines have nothing to do with the rule, add nothing for it and say so in your result.

**May read:** the area's spec, the named code lines, existing tests. **May write:** new files under `testPaths` (guard policies C and D).

**Gate (CLI):** all tests of the implemented rules pass, nothing regressed, locked tests unchanged. The CLI then checks these rules once more; a rule that stays weak is recorded with the open findings. After the last failed attempt the step is skipped; it never blocks the run.

**Result format:** short result block (tests added per rule).
