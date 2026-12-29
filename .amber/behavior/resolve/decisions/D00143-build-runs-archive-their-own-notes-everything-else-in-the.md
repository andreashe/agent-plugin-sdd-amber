# D00143 – Build runs archive their own notes, everything else in the inbox belongs to resolve

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: resolve-6, resolve-68

## Context
The rule that only `resolve` archives inbox content is older than the build runs that clean up after themselves (D00113, D00124).

## Decision
`resolve` stays the only one that settles wishes, findings and questions. A build run archives only the notes its own agents wrote.

## Consequences
After a build the inbox holds only what a person still has to look at.

## Alternatives considered
- Leave the notes of a run to `resolve`: rejected, they caused needless questions.
