# D00053 – Pin Bedrock models in the AgentCore example

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: integrations-23

## Context
Verified in B01 (V9): unpinned aliases resolve to Claude Code's built-in defaults on Bedrock, which may differ from the models a project expects.

## Decision
The example sets `CLAUDE_CODE_USE_BEDROCK=1`, `AWS_REGION` and `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU}_MODEL` from build arguments or the environment. The request field `model` accepts only the aliases `sonnet`, `opus` and `haiku`.

## Consequences
Costs and behavior are predictable.

## Alternatives considered
- Leave aliases unpinned – rejected: results depend on platform defaults.
