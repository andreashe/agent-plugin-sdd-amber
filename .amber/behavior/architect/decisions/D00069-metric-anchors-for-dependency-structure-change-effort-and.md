# D00069 – Metric anchors for dependency structure, change effort and build effort

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: architect-16, architect-23

## Context
architect-23 lets the judge deviate from the metrics by at most one point for dependency structure (K5), change effort (K6) and build effort (K8), but the rubric only gives verbal anchors for 1, 3 and 5. The CLI needs numbers to check the deviation.

## Decision
`arch metrics` writes an anchor per variant: K5 = 1 for a cycle or three or more layer violations, 3 for one or two violations, 5 for none. K6 from the average touched components per scenario: <= 1 -> 5, <= 1.5 -> 4, <= 3 -> 3, <= 4 -> 2, more -> 1. K8 from new components plus new interfaces: <= 2 -> 5, <= 4 -> 4, <= 7 -> 3, <= 10 -> 2, more -> 1. `arch score` rejects a score more than one point away from the anchor.

## Consequences
The thresholds live in `scripts/sdd_amber/arch/metrics.py` and in `skills/architect/rubric.md`; both must change together. Absolute thresholds favour small structures, which matches the rubric's anchor 5 for K4 and K8.

## Alternatives considered
- Thresholds relative to the other variants: rejected, a variant's anchor would change when another variant is added or excluded.
- Thresholds relative to the number of rules in scope: rejected for K8, the rubric speaks of 'many' and 'few' new parts, not of a ratio.
