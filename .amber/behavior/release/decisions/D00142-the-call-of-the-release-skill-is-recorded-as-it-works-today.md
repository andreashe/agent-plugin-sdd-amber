# D00142 – The call of the release skill is recorded as it works today

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: release-F1, release-F3

## Context
Since D00114 the release skill is also started at the end of a build run. The older fixed requirement still said that only the user can start it.

## Decision
The requirement is replaced: the user and the model can start the skill, and `--bump-files` is part of the call.

## Consequences
The two statements about who starts a release no longer contradict each other.

## Alternatives considered
- Make the skill user-only again: rejected, a finished build run could not release by itself.
