# D00036 – `resolve` settles everything with a readiness check; `implement` builds planned rules without asking

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: implement-12, implement-F2, resolve-28, resolve-F2

## Context
No dialogs during a build run. Questions about a feature must be settled beforehand, in one place.

## Decision
`resolve` is the only place where a feature is clarified. It checks every drafted rule against a nine-point readiness list, uses defensible defaults and asks only where no default exists. `implement` builds the `planned` rules of ready features per area (red, green, promote, docs) without asking anything; open points are recorded as assumptions.

## Consequences
Each assumption means the readiness check missed something; `status` counts them and `review` reports them.

## Alternatives considered
- A separate preparation skill before building – rejected: `resolve` already handles the inbox (section 13.1, row 3.8).
- Questions during the build – rejected: no dialogs during a build run.
