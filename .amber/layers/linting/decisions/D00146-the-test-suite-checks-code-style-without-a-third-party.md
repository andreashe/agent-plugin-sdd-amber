# D00146 – The test suite checks code style without a third-party linter

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: linting-1, linting-2, linting-3, linting-4, linting-8, linting-9

## Context
The rules were copied from the preset for other projects: a linter and a formatter after every edit. In this project none was ever chosen, and nothing may have to be installed.

## Decision
A test of the standard suite checks the points that matter most here: valid syntax, no unused imports, no tabs or trailing blanks, a final line break. A third-party tool may be added later as a development tool only.

## Consequences
Style problems show up with the normal test run on every machine. There is no automatic formatting.

## Alternatives considered
- Add Ruff now: rejected, it would be the first thing a contributor has to install.
- Drop all style rules: rejected, unused code had already collected.
