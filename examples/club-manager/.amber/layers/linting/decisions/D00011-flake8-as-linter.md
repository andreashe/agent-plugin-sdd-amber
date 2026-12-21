# D00011 – flake8 as linter

- Status: accepted
- Date: 2026-01-15
- Version: 1.0.0
- Origin: ai
- Supersedes: —
- Rules: linting-1

## Context
A linter keeps the small code base readable.

## Decision
flake8 with a line length of 120 characters is the current linter.

## Consequences
The tool is replaceable, the rule linting-1 is not tied to it.

## Alternatives considered
- Ruff - not installed on the treasurer's laptop.
