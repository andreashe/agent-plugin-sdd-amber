# D00144 – The time limits of the hooks follow measured values

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-9, hooks-74

## Context
The first limits (50 ms, 300 ms, 1 s) were guesses. On Windows starting a process and finding the interpreter already takes longer.

## Decision
The limits are 200 ms without a blueprint, 700 ms for the guard and the edit log, and 1.5 s for the stop check and the session line. They were measured on Windows, the slowest supported platform.

## Consequences
The rule can be checked by measuring. Nothing gets slower.

## Alternatives considered
- Keep the old numbers as goals: rejected, a rule nobody can meet says nothing.
- A hook process that stays running: rejected, a large change for a delay nobody complained about.
