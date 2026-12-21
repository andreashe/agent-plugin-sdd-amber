# D00022 – Subagents never ask the user; only skills do

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: tech-15

## Context
Claude Code removes the question tool from every subagent, and a run that must continue unattended cannot wait for answers.

## Decision
Only the skill itself (the main conversation) asks the user. Subagents return open points in their short result or write them to the inbox. Skills do not use `context: fork`. A skill that cannot ask uses its arguments, an answers file, or the documented default and says so.

## Consequences
Every skill that asks questions accepts `--answers <file>`, so another system can run it without a dialog.

## Alternatives considered
- Fork skills into subagents – rejected: subagents cannot ask the user questions (section 0.1).
