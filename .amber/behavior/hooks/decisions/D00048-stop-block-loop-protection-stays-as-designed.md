# D00048 – Stop-block loop protection stays as designed

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-30, hooks-31, hooks-33

## Context
Verified in B01: Claude Code ends a turn after 8 consecutive Stop-hook blocks (the counter resets whenever Claude calls a tool, and an environment variable can raise it). The Stop input also carries `background_tasks` and `session_crons`.

## Decision
No change to the design of the Stop hook. It relies on `stop_hook_active` and its own progress marker, not on the platform cap, and ignores `background_tasks` and `session_crons`.

## Consequences
The behavior stays independent of platform-internal limits.

## Alternatives considered
- Rely on the platform cap alone – rejected: the cap cannot distinguish progress from no progress.
