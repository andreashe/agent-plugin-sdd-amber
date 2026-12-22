# Step review — independent review of the run (review loop)

**Who acts:** `sdd-amber:amber-reviewer` (model `models.review`, given by `next`), a fresh agent that did not write the code.

**Inputs from `next`:** `inputs.round`, `inputs.maxRounds`; `inputs.findingsFile` (`.amber/.state/review/<run>/round-<n>.json`); `inputs.implemented` (rule IDs of this run); `inputs.alreadyFixed` (findings sent to a fix in earlier rounds); `inputs.testPaths`.

**Task text for the agent:**
> Mode: implement review, round `<round>` of `<maxRounds>`. Review the code and tests written for these rules: `<implemented>` against their rule texts, `Fixed requirements`, `layers/tech`, `layers/linting` and the checklist `${CLAUDE_PLUGIN_ROOT}/skills/review/checklist.md`. Report only real problems: a rule not met or met only partly, a test that does not prove its rule, a bug, a security or robustness problem, clearly unmaintainable code. No style preferences, no praise. These findings were already sent to a fix: `<alreadyFixed>`; report one again only if it is still present (same rule, file and problem wording). Write exactly one file, `<findingsFile>`, as JSON: `{"findings": [{"id": "F1", "severity": "high|medium|low", "rule": "<rule id or null>", "file": "<path or null>", "line": <number or null>, "problem": "<one or two sentences>", "fix": "<the concrete change>"}]}` — an empty list when nothing is wrong. Never write to the inbox in this mode, never ask the user, never change code or tests.

**May read:** the project, the specs and decisions. **May write:** only `<findingsFile>` (guard policies A, C and D).

**Gate (CLI):** the file exists and is valid. The CLI then sorts the findings: `high` and `medium` findings never sent before go to `7 fix <round>` and a further review follows, while rounds are left; a finding that comes back after its fix is not sent again; `low` findings are only recorded. Whatever stays open is written as one `shortcut` decision when the run ends.

**Result format:** short result block (number of findings by severity).
