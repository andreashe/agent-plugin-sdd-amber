# D00072 – Comparison state machine with a next action, and the limits for repair and re-runs

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: architect-15, architect-22, architect-33

## Context
A comparison runs over several agent calls and may be interrupted (architect-33). The repair of architect-15 and the re-run of architect-22 need limits, and the skill must not keep the procedure in its memory.

## Decision
`state.json` holds one of the steps design, repair, judge, record, done, blocked; every `arch` command prints the next action (agent, model, order, inputs, output file). An invalid variant file is excluded like a knocked-out variant (reason `invalid`). When no variant is viable (or the brief is incomplete), the designer gets exactly one repair; a second failure sets `blocked` and writes an inbox item. A rejected score file is moved to `scores-<n>.rejected-<k>.json`; each pass is re-run once, a second rejection of the same pass sets `blocked` with an inbox item. `arch new` with the topic of an open comparison resumes it; a finished comparison of the same topic younger than 30 days whose decision is not superseded makes `arch new` refuse unless `--force`.

## Consequences
The skill is a short loop over `next`; the rebuild's phase 1 can call the same library functions (`sdd_amber.arch.flow`). Rejected files stay in the folder for review.

## Alternatives considered
- Keeping invalid variants out of the exclusion list and failing the command: rejected, it would need a second repair loop.
- Unlimited re-runs: rejected, cost without bound.
