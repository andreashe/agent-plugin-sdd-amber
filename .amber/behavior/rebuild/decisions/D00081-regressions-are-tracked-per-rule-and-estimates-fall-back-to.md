# D00081 – Regressions are tracked per rule, and estimates fall back to the median of all steps

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: rebuild-23, rebuild-25, rebuild-46

## Context
The gates must detect tests that passed before and fail now; the estimate needs a value for phases without a finished step in this run or in the history.

## Decision
After every passing gate that ran the tests the state keeps the rules whose tagged tests all passed (`passing`); a rule of that set that does not pass later is a regression. For the estimate, a remaining step uses the median of its phase in this run, else in earlier runs (`progress-history.jsonl`, other runs only), else the median of all finished steps; without any finished step the estimate is null. The confidence counts the finished steps (this run and history) of the phases of the remaining steps.

## Consequences
Regressions name rules, which is what the reports and the implementer work with.

## Alternatives considered
- Tracking single test cases: rejected, renamed test cases would look like regressions.
