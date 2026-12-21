# D00007 – Failed commands exit with code 2

- Status: accepted
- Date: 2026-01-15
- Version: 1.0.0
- Origin: ai
- Supersedes: —
- Rules: api-6

## Context
Scripts that call the club manager must be able to detect a failure.

## Decision
Every failing command writes `error: <message>` to the error stream, changes no data and exits with code 2.

## Consequences
Argument errors of the parser also exit with code 2, which is the same code.

## Alternatives considered
- Exit code 1 - rejected, it is easily confused with generic failures of the interpreter.
