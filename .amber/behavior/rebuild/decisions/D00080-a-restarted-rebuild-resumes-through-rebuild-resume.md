# D00080 – A restarted rebuild resumes through rebuild resume

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: rebuild-5, rebuild-10, rebuild-11

## Context
`rebuild next` reports paused, blocked and done runs so that the loop stops (section 5.10.1), but starting the skill again must resume a paused run and restart a blocked step with the counter reset.

## Decision
`sdd-amber rebuild resume` sets a paused run back to running (closing a finished pause step) and a blocked run to running with the blocked step reset (attempts 0, times cleared). Without a run it does nothing. The rebuild skill calls it once at its start, before the loop; `rebuild next` never resumes by itself.

## Consequences
A run that the Stop hook paused stays paused until the user starts the skill again. Paused time is excluded from step durations.

## Alternatives considered
- Resuming inside `rebuild next`: rejected, the loop could never stop at a pause.
