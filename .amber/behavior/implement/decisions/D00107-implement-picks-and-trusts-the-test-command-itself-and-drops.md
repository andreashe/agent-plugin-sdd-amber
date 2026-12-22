# D00107 – Implement picks and trusts the test command itself and drops the guard self-test

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: D00096
- Rules: implement-21, implement-19

## Context

The user wants no interaction during an implement run. A real run asked to confirm the test command and trust, and the self-test write of a canary file showed up as a hook error to the user.

## Decision

When `testCommand` is unset, `implement start` chooses it itself: from the project files, otherwise from the language named in `layers/tech`, and stores it with test paths. It records trust for it when the other project commands are already trusted or absent. The choice is named in the start summary. The guard self-test before every start is removed (the rebuild setup keeps its own check).

## Consequences

No dialog about commands remains in `implement`. A project with its own untrusted commands still needs `sdd-amber trust`. The canary stays denied by the guard.

## Alternatives considered

Keep asking (rejected: the user mandated no interaction). Drop the check without a replacement (accepted: the guard is tested by its own suite; hook errors are visible anyway).
