# D00018 – Hooks are no-ops without a blueprint and never break a session

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: hooks-1, hooks-2, hooks-3, hooks-9

## Context
Plugins may be installed for all projects. Hooks run in every session, in projects that have no blueprint, on machines without Python and in unsupported environments.

## Decision
Every hook is silent, exits with code 0 and does nothing unless a blueprint exists. No Python, an unsupported format version, a malformed `amber.json` or an internal error also lead to doing nothing. Hooks never exit with code 2; they block only through the JSON output. The SessionStart hook is on by default and switchable.

## Consequences
A fast path in the launcher avoids starting Python where nothing can be done. Per-project switches in `amber.json` turn single behaviors off.

## Alternatives considered
- Make the SessionStart hook optional and off by default – rejected: the reminder about inbox, trust and format would be missing where it is most useful (section 13.2).
