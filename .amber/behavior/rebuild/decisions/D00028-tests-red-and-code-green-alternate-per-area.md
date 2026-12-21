# D00028 – Tests red and code green alternate per area

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: rebuild-21, rebuild-22

## Context
Tests of later areas need something real to run against, and a large red proof is one huge step.

## Decision
For each area in build order, its tests are written and proven red first, then that area is implemented until green, then the next area follows. The red proof for compiled languages is: no tagged test of the area passes, and a build failure counts as red.

## Consequences
The `.lock-tests` list grows with each area. A failure late in the run wastes less work.

## Alternatives considered
- All tests of all areas first, then all code – rejected (section 13.2).
- 'Every test reports a failure' as red proof – rejected: impossible when the test build does not compile.
