# D00017 – Test results come from JUnit XML (precise) or the exit code (coarse)

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: api-22, api-25, api-F6, tech-11

## Context
Several commands need to know whether the tests of a rule pass, and test frameworks differ.

## Decision
Precise mode: `testReport` points to a JUnit XML report that `testCommand` writes, and a rule passes when at least one test is tagged with it and all its tagged tests passed (skipped tests do not count). Coarse mode: without a report, the command's exit code decides for every rule that has at least one tag. A rebuild always uses precise mode.

## Consequences
Daily development works in small projects without a report; `status` says which mode is active and recommends a report. A project whose framework cannot write JUnit XML only gets coarse results, and cannot be rebuilt until a framework that can is chosen.

## Alternatives considered
- Parse each framework's console output – rejected: unbounded work (section 13.2).
- Require JUnit XML always – rejected: too strict for daily use in small projects.
