# D00052 – AgentCore container and runtime conventions

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: integrations-20, operations-6

## Context
Verified in B01 (V9): the Claude Agent SDK needs Python 3.10 or newer and bundles the Claude Code engine. AgentCore listens on port 8080 (`/invocations`, `/ping`), defaults to ARM64 containers, accepts session IDs of 33–256 characters, limits a request to 15 minutes and a session to 8 hours, and reports busy work through `add_async_task`.

## Decision
The Dockerfile uses Python 3.10 or newer, is built for `linux/arm64` and installs no separate Claude Code. `client.py` uses UUID session IDs (36 characters). `agent.py` runs skill actions in a thread or async task registered with `add_async_task`/`complete_async_task`, never blocking the entrypoint. Skill actions must be resumable because a session ends after 8 hours. The README uses the `agentcore` command-line tool and mentions the starter toolkit.

## Consequences
The plugin itself stays on Python 3.9; only the example container needs 3.10.

## Alternatives considered
- x86_64 image – rejected: ARM64 is the default of the platform.
