# D00131 – The AgentCore reference integration's code lives in examples/, its pages in docs/integration/

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: user
- Supersedes: D00041
- Rules: api-53

## Context
The documentation folder should contain only Markdown files. The code of the reference integration and the integration example scripts were stored under `docs/integration/`. This record replaces D00041, which named that location.

## Decision
The reference integration still uses the Claude Agent SDK on Amazon Bedrock AgentCore: it loads the plugin from a local path and runs skills as prompts, deterministic actions call the CLI with `--json`, skill actions use the SDK with `--answers`, and state is read from the JSON files. Its code lives in `examples/agentcore/`, the integration example scripts in `examples/integration/`. The pages that explain them stay in `docs/integration/`.

## Consequences
It is an example to copy, not part of the plugin runtime. Long runs are started as background tasks and reported busy. Pages link to the code outside `docs/`.

## Alternatives considered
- Keeping the code next to its pages under `docs/integration/` - rejected: documentation folders should hold only Markdown.
- Plain Anthropic SDK - rejected: cannot run `/sdd-amber:<skill>`.
