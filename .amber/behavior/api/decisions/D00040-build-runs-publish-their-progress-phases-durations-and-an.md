# D00040 – Build runs publish their progress, phases, durations and an estimate in `progress.json`

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: api-60, api-F8, rebuild-41, rebuild-F3

## Context
Progress of an implementation must be readable from outside at any time, including phases and how long it takes, in a consistent structure.

## Decision
The CLI writes `.amber/progress.json` atomically at every state change of an `implement` or rebuild run, with fixed phase IDs, step and rule states, durations (pauses excluded), percentages and an estimate with method and confidence. A history of step durations improves estimates. A stalled run is reported by `status`, never guessed by the file.

## Consequences
One schema serves both kinds of run. The estimate is never a promise.

## Alternatives considered
- Only the run state files – rejected: they are the CLI's working state, not a stable view for readers.
