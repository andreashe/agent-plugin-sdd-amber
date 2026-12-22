# D00120 – The stop check waits for an agent working on a handed-out step

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: hooks-68

## Context

The stop check paused an implement run with "stopped without progress" while a background agent was still working on the current step: the main conversation ended its turn to wait for the agent, was blocked once, said it was waiting and stopped again. Resuming worked, but the run looked broken and needed a restart.

## Decision

When no progress was made since the previous block but the current step was handed out with `next` (state running) and the run is not stalled (last update younger than the longest step plus 15 minutes), the stop is allowed without pausing; the run stays running and the agent's notification continues the loop. The continue message mentions this case. In every other case without progress the run is paused as before.

## Consequences

Waiting for a background agent is not a stop. A run whose agent died is still caught: it becomes stalled and the next stop pauses it.

## Alternatives considered

Never pause (rejected: a stuck loop would block every stop of the session). Read the background task list of Claude Code (rejected: the hook input does not contain it).
