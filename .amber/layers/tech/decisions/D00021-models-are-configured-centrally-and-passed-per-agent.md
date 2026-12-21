# D00021 – Models are configured centrally and passed per agent invocation

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: tech-14

## Context
The model for each task (cheap for extraction, strong for architecture) must be configurable in one place and must not be hardcoded in skill or agent files.

## Decision
The single source of truth is `.amber/rebuild.md` (section Models) for a rebuild and `amber.json` → `models` otherwise. Skills pass the configured alias as the `model` parameter of the Agent tool call; `inherit` means passing none. Agent files use `model: inherit`. Allowed aliases are `haiku`, `sonnet`, `opus`, `fable` and `inherit`.

## Consequences
No model name appears in a skill or agent file. Organization settings or environment variables can override the configured models; there is no deterministic check that an agent really ran on the configured model.

## Alternatives considered
- Generate agent copies in `.claude/agents/` – rejected: writes and deletes user-visible files (section 13.2).
- Model in agent frontmatter – rejected: not central.
