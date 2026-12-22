---
name: review
description: Quality review of code and blueprint by a fresh reviewer agent. Runs the deterministic checks first (validate, tests, api-diff, golden, lint), hands the results to the agent and collects its findings in an inbox report. Changes nothing.
when_to_use: After a feature is finished or before a release, not after every small change. Use --area to restrict the scope and --model to pick the reviewing model.
argument-hint: [--area <name>] [--model <alias>]
disable-model-invocation: false
allowed-tools: Bash(sdd-amber *)
---

# review — quality review

## The most important rules (keep them even after compaction)
- **First action:** `sdd-amber preflight --skill review --json`. The review **never changes code or specs**; it only produces a report in `.amber/inbox/` that `/sdd-amber:resolve` handles after the user decides.
- **Hard checks first, then the agent.** Run the deterministic checks yourself and hand their results to the reviewer. A check that cannot run is **unverified**, never passed.
- **The reviewer is `sdd-amber:amber-reviewer`** in a fresh context (it sees no part of this conversation). Model: the `--model <alias>` argument, else `models.review` from preflight; pass it as the Agent tool's `model` parameter (`inherit` → omit). Ideally it differs from the model that wrote the code.
- **Never read findings or files into this conversation and never ask the agent for file contents.** You only see its short result block.
- **No questions to the user.** The review runs without a dialog; defaults are listed in the summary. A refused permission to run `sdd-amber` is an operator error: say so (allow `Bash(sdd-amber *)`) and stop.
- Never perform git write operations. Never write anything except through `sdd-amber` and the agent's report.

## Step 0 — preflight
`sdd-amber preflight --skill review --json`: no blueprint → stop, point to `/sdd-amber:init`; `needs-migrate` → `/sdd-amber:migrate`; `too-new` → update the plugin; `referenceBlock.rulebookImport` false → read `.amber/README.md`. A rebuild or implement run in progress (`run.inProgress`) → stop: review runs outside runs (the rebuild has its own review phase). Remember `models.review` and `trust.state`. Arguments: `--area <name>` (scope), `--model <alias>` (a model alias or `inherit`).

## Step 1 — hard checks (outside a rebuild)
`sdd-amber phase step checks` (progress for other applications; never fails the skill).
Run each, keep only `result` (`pass` | `fail` | `unverified`), the counts and a short list of failing items. Failing output goes into the task for the agent, trimmed to what is needed (at most ~30 lines per check).
1. `sdd-amber validate --json`.
2. `sdd-amber status --run-tests --json` (tests only run with a trusted `testCommand`; `trust.state` other than `trusted` → unverified: say "run `sdd-amber trust` after checking the commands").
3. `sdd-amber api-diff --json` — exit 3 / `unverified` when the project has no API contract or export command.
4. `sdd-amber golden --json` (with `--area <name>` when scoped).
5. `lintCheckCommand` of `.amber/amber.json`, if set: run it exactly as stored, only when `trust.state` is `trusted`; otherwise report it as unverified. No command configured → not applicable (not a finding).
A failed check does not stop the review.

## Step 2 — scope and agents
1. Scope: the whole project, or with `--area <name>` only that area and the files mapped to it by `areaPaths`.
2. Small project (`sdd-amber inventory --summary --json` shows at most about 60,000 estimated tokens, or `--area` is given) → **one** reviewer. Large project → **one reviewer per area** from `behavior/overview.md` (start them one after another or a few in parallel), each with its own scope.
3. Report names: today's date `<d>`. Look in `.amber/inbox/` for `review-<d>.md` and `review-<d>-<n>.md`; use the first free name (`review-<d>.md`, then `review-<d>-2.md`, …). Every agent gets its own file name; never reuse a name.

## Step 3 — start the reviewer(s)
`sdd-amber phase step review` (progress for other applications; never fails the skill).
Task text per agent:
> Scope: <whole project | area `<id>` and its mapped files: <patterns>>. Checklist: `${CLAUDE_PLUGIN_ROOT}/skills/review/checklist.md` (read it first). Report file: `.amber/inbox/<report name>`. Results of the hard checks (state, then failing items):
> - validate: <pass|fail|unverified> <items>
> - tests (status --run-tests): … - api-diff: … - golden: … - lint: <pass|fail|unverified|not configured> …
> Report every failed check as a finding, every unverified check as one "could not be verified" finding. Also list the assumptions recorded by implement runs (`.amber/inbox/implement-assumption-*.md`).

Wait for the result block(s). `partial` or `blocked` → say what is missing; do not retry more than once.

## Step 4 — finish
`sdd-amber phase step finish` (progress for other applications; never fails the skill).
1. Summary (a few lines): scope, model used, hard checks with their state, report file(s), findings by severity (sum of the agents' `Counts` lines), failed or unverified checks, defaults used.
2. `sdd-amber inbox status --json --exit-zero` is refreshed automatically; mention that the report is now an inbox item.
3. `sdd-amber last-run --skill review --result <ok|partial|blocked> --summary "<summary>" --changed <references as `kind:id`, e.g. `file:<report path>`>`.
4. End with the next command: `/sdd-amber:resolve` to turn the findings into questions and decisions.
