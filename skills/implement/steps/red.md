# Step red — tests of one area

**Who acts:** `sdd-amber:amber-test-writer` (model `models.tests`, given by `next`).

**Inputs from `next`:** `inputs.area`; `inputs.rules` = `[{id, text}]` (only the rules in scope, all `planned`); `inputs.testPaths`; `inputs.assumptionsFile` (`.amber/inbox/implement-assumption-<date>.md`).

**Task text for the agent:**
> Area `<area>`. Write the behavior tests for exactly these rules, each test tagged with its rule ID in square brackets in the test name, e.g. `[fees-3]` (pattern `testRuleTagPattern` in `amber.json`): `<rules: one "- id – text" per line>`. Tests go under `<testPaths>`, exercise the software from the outside and must fail now (no code exists for these rules). Never ask the user. If a rule leaves a point open, take the reading closest to the rule text and append the assumption to `<assumptionsFile>`.
> Assumptions file format: if it does not exist, create it with the inbox header (front matter with `source: implement`, `date`, `kind: note`, `areas`), then entries; otherwise append. Each entry: rule ID, the open point, the reading you chose, why.

**May read:** the area's spec and `Rationale`, `layers/tech`, existing tests. **May write:** unlocked files under `testPaths` and `.amber/inbox/**` (guard policies C and D). Do not change locked tests.

**Gate (CLI):** every rule in scope has a tagged test; none of these tests passes; no previously passing tagged test fails. The CLI then adds the new test files to `.amber/.lock-tests`.

**Result format:** short result block (test files, rules covered, assumptions written). Hand `lastFailure` back verbatim on retries.
