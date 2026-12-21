# D00038 – Business reasons are kept: a `Rationale` section in every spec, business reasons in audit events

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-29, data-F6

## Context
The business justification given with a request must never be lost; it must stand next to what the system does. Models weigh alternatives and write edge-case tests better when they know why a rule exists.

## Decision
Every `spec.md` has a `Rationale` section with entries of rule IDs, reason, basis (`stated`, `derived`, `not stated`) and origin. Feature events carry a business reason, and requirements may carry their own. Reasons are written in new words with the full substance, and are never invented. A rebuild never drops a rule whose reason is `stated` without a decision of the user.

## Consequences
`validate` warns on rules without an entry; `status` counts them; the architect, the test writer and `review` use the reasons.

## Alternatives considered
- Reasons only in decision records – rejected: they explain a choice between alternatives, not why a rule exists at all.
