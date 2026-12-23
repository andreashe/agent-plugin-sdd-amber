# Step 6 — fix (resolve the review findings of one round)

**Who acts:** `sdd-amber:amber-implementer` (model `implement`).

**Inputs from `next`:** `inputs.round`; `inputs.findings` (`[{id, severity, rule, file, line, problem, fix}]`, each sent exactly once); `inputs.testPaths`.

**Task text for the agent:**
> Review round `<round>`: resolve these findings in the code: `<findings: one "- id (severity, rule, file:line): problem — fix" per line>`. Change the code, never the tests (`<testPaths>`, locked files), protected configuration or the blueprint. If a finding is wrong, would break a rule or can only be solved in a test, leave it and say why in your result; do not ask the user. All tests must stay green.

**May read:** the project and the blueprint. **Not** the old code. **May write:** like `green`: the project outside tests and protected paths.

**Gate (CLI):** ticked rules still pass, no regression, hashes unchanged, the lint check passes, and all hard checks of `5 verify` pass again (the report is written anew). The next review round checks the result.

**Result format:** short result block (findings fixed, findings left with the reason).
