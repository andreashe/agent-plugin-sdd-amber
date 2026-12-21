# D00074 – Judges report constraint violations in the score file as a knock-out

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: architect-14

## Context
K1 also forbids contradicting `Origin: user` decisions of kept layers and of `layers/tech`; the spec says the judge checks this, but the score file format has no place for it.

## Decision
The score file may contain `constraintViolations`: variant letter -> one sentence naming the constraint ID. A variant named by any accepted pass is excluded from the decision (it keeps its scores in `result.md`). If every judged variant is excluded this way, the comparison is blocked with an inbox item.

## Consequences
The scores schema gains the optional key. `result.md`, the decision record and the audit event show such a variant as excluded with the reason.

## Alternatives considered
- Excluding only when both passes agree: rejected, a contradiction of a user decision is a knock-out, not a matter of opinion.
