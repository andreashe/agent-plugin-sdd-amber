# D00011 – Fixed requirements mark literal user mandates

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-27

## Context
Some things the user demands literally (a command that must run exactly like this, a bank export format). A rebuild must not 'improve' them, while everything the AI invented may be improved.

## Decision
Literal user mandates are recorded as fixed requirements (`<area>-F<n>`) in a separate table with a Source column. Literal material belonging to them is stored under `attachments/`. A rebuild must keep them exactly.

## Consequences
Fixed requirements are verified one by one in a rebuild. Without the exact wording, `resolve` asks the user instead of guessing.

## Alternatives considered
- Mark mandates only in prose – rejected: scripts could not track status or verification (section 13.1, row 3.3).
