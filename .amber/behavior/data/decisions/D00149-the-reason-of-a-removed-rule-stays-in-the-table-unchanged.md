# D00149 – The reason of a removed rule stays in the table unchanged

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: data-32, data-99

## Context
The old rule asked to strike through the reason of a removed rule. No specification does it, and one reason often covers removed and current rules together.

## Decision
Only the rule itself is struck through. Its reason stays readable.

## Consequences
Shared reasons need no splitting.

## Alternatives considered
- Strike through all old reasons: rejected, shared entries would have to be split without any benefit.
