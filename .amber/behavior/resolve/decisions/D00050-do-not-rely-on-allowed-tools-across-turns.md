# D00050 – Do not rely on `allowed-tools` across turns

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: resolve-48

## Context
Verified in B01: in the main conversation the `allowed-tools` grant of a skill clears when the user sends a message after the invoking turn; in auto mode the classifier can still block listed commands.

## Decision
Every skill keeps `allowed-tools: Bash(sdd-amber *)`, and `docs/user/configuration.md` recommends the permanent rule `Bash(sdd-amber *)` in `.claude/settings.json`. Skills treat a permission refusal of `sdd-amber` as an operator error and say so with a clear message.

## Consequences
Multi-turn skills (`resolve`, `rebuild`, `implement`) work with the permanent rule.

## Alternatives considered
- Rely on `allowed-tools` only – rejected: the grant does not last across turns.
