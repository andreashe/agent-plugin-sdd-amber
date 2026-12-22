# D00106 – Readiness fails only on an explicit marker

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: D00083
- Rules: implement-20

## Context

The readiness check treated the word "failed" anywhere in the Readiness section as a failed point. A normal edge-case sentence ("a failed write ends with a non-zero status") stopped the whole implement run with an empty scope.

## Decision

A readiness point fails only when a line, or the value after a label on that line, begins with `not ready`, `not passed` or `failed`, or when a task-list box `[ ]` is unticked. The same words inside a sentence do not count. The resolver writes `Not ready:` only for a real gap.

## Consequences

Prose about error behavior no longer blocks a run. A real failure is still found and still blocks.

## Alternatives considered

Keep the loose word match (rejected: false positives stop the user's work). Ignore the section completely (rejected: a real failure would pass).
