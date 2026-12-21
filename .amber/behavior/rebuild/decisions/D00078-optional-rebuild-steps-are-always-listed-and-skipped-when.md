# D00078 – Optional rebuild steps are always listed and skipped when unused

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: rebuild-6, rebuild-16, rebuild-43, rebuild-42

## Context
The step total of a run must be known from the start (rebuild-43), while the comparison steps, the third judging pass, the pause and the review are optional. A kept technology layer may still need a comparison when a trigger applies (rebuild-16).

## Decision
Every rebuild has the same step list: setup, variants, judge-1, judge-2, judge-3, architecture, pause, skeleton, red/green per area, refactor, verify, review, docs, done. Steps that the configuration does not use start as `skipped`; judge-3 is skipped at run time when the two passes agree, and the judge steps are skipped when only one variant is viable. With `layers/tech: keep` the comparison is off by default; `sdd-amber rebuild advance --trigger <T1..T5>` at the setup step switches it on. `progress.json` lists all 14 phase IDs for both kinds of run.

## Consequences
The list has one shape for every rebuild; a skipped step counts as finished for `percent.steps`. Only repair steps change the total.

## Alternatives considered
- Leaving unused steps out of the list: rejected, judge-3 would have to be added during the run.
