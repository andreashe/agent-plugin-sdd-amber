# D00031 – The full feature workflow applies only when behavior rules change

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: hooks-36, hooks-F3

## Context
The full workflow (planned, red, green, promote) costs tokens and time and should protect behavior only where needed.

## Decision
The full workflow applies when a rule or fixed requirement in `behavior/` is added, replaced or removed. Bug fixes where the code violates a rule get a light path (one reproducing test, then the fix). Layer rules need a rule and, if a choice was made, a decision, but no red tests. Refactoring and similar changes need no workflow and end with `Blueprint unchanged: <reason>`. The Stop hook follows the same threshold.

## Consequences
One to three tests per rule and one red proof per change keep the overhead small.

## Alternatives considered
- Full workflow for every change – rejected: avoidable overhead for small changes (section 13.1, row 6.2.1).
