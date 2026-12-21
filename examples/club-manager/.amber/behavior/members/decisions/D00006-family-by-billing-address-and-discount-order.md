# D00006 – Family by billing address and discount order

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: members-4, fees-7, fees-8

## Context
The club asked for a discount for large families (see audit event E00002). The request did not say what counts as a family or in which order reductions apply.

## Decision
A family is the group of members with the same billing address (children count). The family discount is applied after the half-year reduction of a member who joined in July or later.

## Consequences
Members who live together but are registered under different address lines are not recognised.

## Alternatives considered
- Family defined by an explicit family number - rejected, it would need a new field for every member.
- Discount before the half-year reduction - rejected, it would give late-joining families more than intended.
