# D00092 – A main thread started with --agent counts as the main conversation; plugin agents write only inside the project

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-49, hooks-50, hooks-53, hooks-54, hooks-55

## Context
D00042 says agent rules need `agent_id`, and that a main thread started with `claude --agent sdd-amber:amber-x` is "documented, not special-cased". The agent table of section 6.5 names only where each agent may write; it says nothing about files outside the project, and nothing about `amber-*` names that are not plugin agents.

## Decision
Policy C applies only when the part of `agent_type` after the last `:` starts with `amber-` and `agent_id` is present. A `--agent` main thread (no `agent_id`) is the main conversation: no policy C limits, and during a run policy D denies its writes like any main conversation. The write areas of the table are exhaustive: a plugin agent may not write outside the project (null devices such as `/dev/null` are not files). A subagent whose type starts with `amber-` but is not one of the eight plugin agents has no write area and may not write at all.

## Consequences
An `amber-` named agent of another plugin or of the user cannot write while the plugin is enabled; it must be renamed. Agents that need scratch files use the inbox or the project.

## Alternatives considered
- Treat a `--agent` main thread like the named agent – rejected: the user started it and the payload cannot tell it apart from a normal main thread with that setting.
- Let plugin agents write outside the project – rejected: the table lists where they may write, and `/tmp` is a way around the test lock.
