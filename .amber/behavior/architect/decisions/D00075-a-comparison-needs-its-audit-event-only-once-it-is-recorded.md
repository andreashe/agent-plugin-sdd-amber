# D00075 – A comparison needs its audit event only once it is recorded

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: architect-32, architect-33

## Context
Validate treats 'an architecture comparison without an architecture event' as an error, but the event is created only at the end (`arch record`). A comparison in progress or blocked would make the blueprint invalid for its whole duration.

## Decision
A comparison folder counts as recorded once its `result.md` exists. Only recorded comparisons need an architecture event; folders without `result.md` (in progress or blocked) are not an error.

## Consequences
`validate` stays clean while a comparison runs. `arch record` writes `result.md` before the event; a crash between both leaves an error that the next `arch record` resolves.

## Alternatives considered
- Creating the event at `arch new`: rejected, events are immutable and the result is not known yet.
