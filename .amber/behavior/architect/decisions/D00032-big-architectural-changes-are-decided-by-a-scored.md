# D00032 – Big architectural changes are decided by a scored comparison of up to three variants

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: architect-1, architect-F2, rebuild-16

## Context
Hard-to-undo architecture changes deserve more than one model's first idea, and the comparison must not cost more than the feature it protects.

## Decision
When one of the triggers T1–T5 applies, up to three variants are designed, checked by script (knock-out, structural metrics), scored with an eight-criterion rubric with mandatory evidence, and the best becomes a decision record. The comparison starts automatically and without questions, and never reads code.

## Consequences
No comparison runs when the user prescribed the solution, an `Origin: user` decision already settles it, or a recent comparison still applies.

## Alternatives considered
- Decide without alternatives – rejected: hard-to-undo choices need a documented comparison.
- Judge by free text only – rejected: the rubric, metrics and evidence rule make judging a structured task.
