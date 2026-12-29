# D00154 – An open question leaves out its rules instead of stopping the run

- Status: accepted
- Date: 2026-12-29
- Version: 0.3.0
- Origin: ai
- Supersedes: —
- Rules: implement-28, implement-40

## Context
One unanswered question about one planned rule stopped the whole run. Now that `resolve` runs as part of `implement`, a new question would regularly prevent the build of everything else.

## Decision
Without a selection of rules or a feature, the rules a question is about are left out and named. The start is refused only when nothing else remains, or when the selected rules themselves are concerned.

## Consequences
Independent work goes on. The left out rules stay planned and are built by the next run after the answer.

## Alternatives considered
- Keep stopping: rejected, the user would have to name every other rule by hand.
