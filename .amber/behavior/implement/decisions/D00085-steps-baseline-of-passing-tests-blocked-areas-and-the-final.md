# D00085 – Steps, baseline of passing tests, blocked areas and the final summary

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: implement-7, implement-10, implement-13, implement-17

## Context
The spec fixes the order red, green, promote, docs but not the details of failure handling and the regression baseline.

## Decision
Steps: `0 setup` (done by `start`), per area `2 red`, `3 green`, `4 promote`, then `5 docs` and `done` (9 steps for two areas). `promote` and `done` are carried out by `next`. `start` runs the tests once to record the rules that already pass (precise mode only); red and green gates fail when one of them fails later. In coarse mode (no JUnit report) the regression check is skipped and red means the test command fails. After `rebuild.maxAttempts` failed attempts at red, green or promote the area is blocked: its rules stay planned, its remaining steps are skipped, an inbox note (`implement-<date>-<n>.md`, source external) explains why, and the run goes on; a failing `docs` step stops the run as `blocked`. The `docs` step is skipped when no rule was built. The final summary holds the implemented rules, rules still planned, blocked areas, assumption files and the features whose status changed.

## Consequences
Test files of a blocked area stay in the project (red) and locked until the run ends. A run in which every area is blocked still ends as `done`, with the blocked list in the summary.

## Alternatives considered
- Re-running the whole run on a blocked area: rejected, resume of a blocked docs step and a new `start --area` cover it.

