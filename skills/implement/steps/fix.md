# Step fix — resolve the review findings of one round

**Who acts:** `sdd-amber:amber-implementer` (model `models.implement`, given by `next`).

**Inputs from `next`:** `inputs.round`; `inputs.findings` (`[{id, severity, rule, file, line, problem, fix}]`, each sent exactly once); `inputs.testPaths`.

**Task text for the agent:**
> Review round `<round>`: resolve these findings in the code: `<findings: one "- id (severity, rule, file:line): problem — fix" per line>`. Change the code (and `docs/` where a finding concerns them), never the tests (`<testPaths>`, locked files) and never the blueprint. If a finding is wrong or would break a rule, leave it and say why in your result; do not ask the user. All tests must stay green.

**May read:** the project and the blueprint. **May write:** non-test project files (guard policies C and D).

**Gate (CLI):** implemented rules still pass, no previously passing test fails, locked tests unchanged. The next review round checks the result.

**Result format:** short result block (findings fixed, findings left with the reason).
