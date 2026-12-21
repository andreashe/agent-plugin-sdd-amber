# D00047 – Keep hook output below 9,000 characters

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-8

## Context
Verified in B01: context added by a hook above 10,000 characters is saved to a file and replaced by a path and a 2,000-character preview that Claude does not open.

## Decision
All hook outputs (the SessionStart text, Stop and PostToolUse reasons) are truncated to 9,000 characters with an explicit suffix telling the reader to run `sdd-amber status`.

## Consequences
Hook feedback is never silently replaced by a file path.

## Alternatives considered
- Truncate at exactly 10,000 characters – rejected: no safety margin.
