# D00151 – The build order of a rebuild stays approximate

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: —

## Context
The overview names areas without their dependencies, so a rebuild cannot know the ideal order. It builds `data` first, then the areas in the order of the overview, and `api` and `integrations` last.

## Decision
This order stays. Whoever needs another one changes the list in `rebuild.md` before the start.

## Consequences
An area may be built before one it depends on. Its tests then fail until the other one exists, which the gates notice.

## Alternatives considered
- Record dependencies in the overview and sort by them: rejected, everybody would have to maintain a column that only a rebuild reads.
