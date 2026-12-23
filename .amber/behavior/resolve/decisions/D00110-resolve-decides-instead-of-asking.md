# D00110 – Resolve decides instead of asking

- Status: superseded by D00129
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: resolve-49, resolve-31

## Context

The user wants the resolver to ask far less and to find a good solution itself.

## Decision

The resolver decides every open point that has a conventional or simplest reading, records it in the rules, the readiness text and (for a choice between alternatives) a decision with `Origin: ai`. It writes a question only for readings that differ clearly and cannot be ranked, for contradictions with existing rules or user decisions, for incompatible data changes and for literal wording only the user knows.

## Consequences

Fewer questions per round. A wrong default is visible in the readiness text and can be changed by a note.

## Alternatives considered

Keep always asking for several readings (rejected).
