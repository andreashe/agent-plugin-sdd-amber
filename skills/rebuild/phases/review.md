# Step 6 — review (review loop; only when `review-at-end: yes`)

**Who acts:** `sdd-amber:amber-reviewer` (model `review`), a fresh agent that did not write the code.

**Inputs from `next`:** `inputs.round`, `inputs.maxRounds`; `inputs.findingsFile` (`.amber/.state/review/<run>/round-<n>.json`); `inputs.implemented` (rule IDs built by this rebuild); `inputs.alreadyFixed` (findings sent to a fix in earlier rounds); `inputs.checkRules` (planned rules that only a reviewer can check, `[{id, text, spec}]`); `inputs.report` (the verification report).

**Task text for the agent:**
> Mode: implement review (of a rebuild), round `<round>` of `<maxRounds>`. Review the code and tests of the whole project against the rule texts of `<implemented>`, `Fixed requirements`, `layers/tech`, `layers/linting` and the checklist `${CLAUDE_PLUGIN_ROOT}/skills/review/checklist.md`. The user documentation is written after this step: do not report that it is missing. Report only real problems: a rule not met or met only partly, a test that does not prove its rule, a bug, a security or robustness problem, clearly unmaintainable code. No style preferences, no praise. Also check each of these rules: `<checkRules>`. A rule that is not met gets a finding with its `rule` ID and severity `high` or `medium`; a rule you cannot check from the project gets a `low` finding with its `rule` ID. The CLI sets every checked rule without such a finding to `implemented`. These findings were already sent to a fix: `<alreadyFixed>`; report one again only if it is still present (same rule, file and problem wording). Write exactly one file, `<findingsFile>`, as JSON: `{"findings": [{"id": "F1", "severity": "high|medium|low", "rule": "<rule id or null>", "file": "<path or null>", "line": <number or null>, "problem": "<one or two sentences>", "fix": "<the concrete change>"}]}` — an empty list when nothing is wrong. Never write to the inbox in this mode, never ask the user, never change code or tests.

**May read:** the project and the blueprint. **Not** the old code. **May write:** only `<findingsFile>`.

**Gate (CLI):** the file exists and is valid. `high` and `medium` findings never sent before go to `6 fix <round>` and a further review follows, while rounds are left; a finding that comes back after its fix is not sent again; `low` findings are only recorded. What stays open becomes one `shortcut` decision when the run ends. After the last failed attempt the review is skipped; it never blocks the rebuild.

**Result format:** short result block (number of findings by severity).
