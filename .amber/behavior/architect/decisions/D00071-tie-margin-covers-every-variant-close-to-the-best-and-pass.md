# D00071 – Tie margin covers every variant close to the best, and pass winners use the same tie-break chain

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: architect-26, architect-27

## Context
architect-27 applies the tie-breaks when 'the two best final scores differ by less than the tie margin'. With three variants all three can be within the margin, and a single pass can have two variants with the same weighted score, which matters for the agreement check (architect-26).

## Decision
Every eligible variant whose final score is within the tie margin of the best one takes part in the tie-break (with two candidates this is exactly the rule of the spec). The tie-break steps are applied in order and each keeps only the best candidates: no cycles and no layer violations, then fewer new components plus new interfaces, then the lower average scenario count, then variant a (or the first letter when a is not among them). The winner of a single pass with equal top scores is chosen by the same chain. Scores are rounded to four decimals before comparing.

## Consequences
Decisions are deterministic and reproducible from the files; `result.md` names the rule that decided and the candidates.

## Alternatives considered
- Only the top two variants: rejected, a third variant inside the margin would be ignored although it is as good.
- Declaring disagreement when a pass has a tie: rejected, it would trigger expensive third passes for nothing.
