# D00059 – Order of the next action in status

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: status-19

## Context
status-19 requires exactly one next action but does not say which wins when several apply.

## Decision
The order is: update-plugin, run-migrate, fix-validation, trust-commands, answer-questions, fix-blocked, resume-run, run-resolve, run-implement, none. Problems that make everything else unreliable come first, then actions only the user can take, then runs, then work the plugin can do.

## Consequences
The order is implemented in one function (`status/nextaction.py`) and documented in its docstring. Changing it is a one-place change.

## Alternatives considered
- Ordering by effort: rejected, a blocked format or invalid blueprint makes any other action unsafe.
- Returning a list of actions: rejected, status-19 asks for one.
