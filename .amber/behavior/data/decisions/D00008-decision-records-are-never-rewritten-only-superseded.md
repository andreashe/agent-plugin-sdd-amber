# D00008 – Decision records are never rewritten, only superseded

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-35, data-37, data-F8

## Context
The reasons for a choice are most valuable when they are still there years later. Rewriting a record would hide what was once decided and why.

## Decision
After creation only two things may change in a record: its `Status:` line (to `superseded by D<nnnnn>`) and its `Version:` line (once, from `unreleased` to a version number, by `release`). A new decision supersedes an older one and sets `Supersedes:`; the links are checked in both directions.

## Consequences
Superseded and rejected decisions are read only when something is about to be reintroduced. Records are never deleted.

## Alternatives considered
- Let `release` rewrite records freely – rejected: 'never rewrite' would be contradicted by 'release fills the version' (section 13.1, row 3.4).
