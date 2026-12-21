# D00087 – A run's stop progress is its step number plus ticked rules, per session and per turn

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-30, hooks-31

## Context
The spec says the Stop hook compares the run's progress marker with the marker of its previous block, and that a block without a previous block in this turn is always allowed to continue the loop. It does not say how a turn is recognised.

## Decision
The marker is the run kind, the step number and the number of ticked rules (not the failure count). It is stored in `.amber/.state/stop-progress.json` with the session ID. A new turn is recognised by `stop_hook_active` being false: then there is no previous block and the hook blocks. With `stop_hook_active` true, the same marker from the same session means no progress: the run is paused with 'stopped without progress' and the stop is allowed. Another session's marker counts as no previous block. The file is deleted when no run is running.

## Consequences
A failed attempt alone is no progress, but the run blocks itself after its maximum attempts. The engine, not the hook, decides what a step is.

## Alternatives considered
- Count failed attempts as progress – rejected: a loop that fails the same step forever would never pause.
