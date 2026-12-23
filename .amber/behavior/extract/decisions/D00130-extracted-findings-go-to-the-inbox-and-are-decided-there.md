# D00130 – Extracted findings go to the inbox and are decided there without the user

- Status: accepted
- Date: 2026-12-23
- Version: unreleased
- Origin: user
- Supersedes: D00025
- Rules: extract-1

## Context

D00025 kept extracted findings out of the specs until the user had answered questions about them. The user no longer wants these questions (D00129), but a cheap model still misclassifies some items.

## Decision

`extract` still writes every finding, classified and with evidence, to the inbox and nothing into a `spec.md`; session history output stays in `.amber/.state/history/`. `resolve`, which runs on a stronger model and sees all findings of an area together, decides about them without asking.

## Consequences

The separation between reading and deciding stays. The number of findings no longer matters for the user's workload. Extracted rules without tests are still shown as without test.

## Alternatives considered

- Let `extract` write specs directly (rejected: one agent sees only its chunk and cannot settle contradictions between chunks).
- Keep the user in the loop (rejected by the user).
