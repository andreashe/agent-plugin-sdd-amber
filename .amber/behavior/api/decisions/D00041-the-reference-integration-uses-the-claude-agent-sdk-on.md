# D00041 – The reference integration uses the Claude Agent SDK on Amazon Bedrock AgentCore: CLI for deterministic actions, skills through the SDK

- Status: superseded by D00131
- Date: 2026-12-21
- Version: 0.1.0
- Origin: user
- Supersedes: —
- Rules: api-53

## Context
A practical example of using the plugin and its skills from a hosted agent is wanted. The plain Anthropic SDK talks to the Messages API and cannot run plugins, skills, hooks or subagents.

## Decision
The reference integration under `docs/integration/agentcore/` uses the Claude Agent SDK, which runs the Claude Code engine inside a program, loads the plugin from a local path and runs skills as prompts. Deterministic actions call the CLI with `--json`; skill actions use the SDK with `--answers`; state is read from the JSON files.

## Consequences
It is an example to copy, not part of the plugin runtime. Long runs are started as background tasks and reported busy.

## Alternatives considered
- Plain Anthropic SDK – rejected: cannot run `/sdd-amber:<skill>`.
