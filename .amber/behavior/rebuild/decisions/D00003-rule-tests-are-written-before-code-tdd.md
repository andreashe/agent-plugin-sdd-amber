# D00003 – Rule tests are written before code (TDD)

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: rebuild-21

## Context
A rebuild may throw away all code; as long as the behavior tests pass, the behavior is preserved. That only holds if the tests exist first and prove that they can fail.

## Decision
Tests come first: a rule becomes `planned`, its tagged tests are written and proven red, the code is written until green, and only then does the rule become `implemented` through `sdd-amber rules promote`. In a rebuild this runs per area (tests red, then code green).

## Consequences
Rebuild and implement have a red gate (no tagged test of the area may pass before code exists) and a green gate. The Stop hook and the rulebook remind about `planned` rules.

## Alternatives considered
- Write all tests of all areas first, then all code – rejected: later tests cannot use anything real, the red proof is one huge step, and a failure late in the run wastes more work (section 13.2).
- Implement first, tag tests afterwards – rejected: tests would describe the code instead of the rule.
