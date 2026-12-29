# D00140 – The fixed command list names last-run and phase step

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: api-F13, api-F14

## Context
The exact list of subcommands left out two commands that every skill calls at its start and end.

## Decision
The list is written again with `last-run` and `phase step`. Nothing in the program changes.

## Consequences
The list and the program agree, and the test of the command names can compare both directions.

## Alternatives considered
- Keep the list and treat the two commands as additions: rejected, because the list says it is exact.
