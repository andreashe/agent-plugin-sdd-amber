# D00012 – The rulebook is imported into every session through CLAUDE.md

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: init-F2, init-F3

## Context
A pointer the model has to follow voluntarily is the instruction most likely to be ignored. The rules for working with the blueprint must be in every session and survive compaction.

## Decision
`init` adds one block to `CLAUDE.md` that imports the rulebook with `@.amber/README.md`, and a plain pointer block to `AGENTS.md`. The rulebook is limited to 150 lines to bound the token cost; its managed block is owned by the plugin.

## Consequences
Claude Code loads the rulebook into every session and re-injects it after compaction. Subagents receive it through the project `CLAUDE.md`. Up to 150 lines are loaded into every session and every subagent.

## Alternatives considered
- A plain pointer – rejected: cheapest, but relies on the model choosing to read it (section 13.2).
- Injecting the rulebook through a hook – rejected: more moving parts for the same effect.
