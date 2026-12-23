# D00125 – The README lists only the skills a user types

- Status: accepted
- Date: 2026-12-23
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: docs-16

## Context
The README listed all skills alike. Architecture comparison, review, release and migration mostly run without the user, so a new user learned commands they rarely need.

## Decision
The README lists only the skills a user has to type and says in one sentence that the others run by themselves. The skills reference for users keeps them in a separate table with the cases for a manual start. The developer documentation explains what starts them.

## Consequences
A manual start of these skills is found one click away from the README.

## Alternatives considered
- Describing them only in the developer documentation: rejected, messages send the user to `migrate`, and work built without `implement` needs a manual `release` or `review`.
