# D00056 – Documentation states that the plugin targets Claude Code only

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: docs-8

## Context
Verified in B01: Claude.ai and Cowork do not install a plugin with a top-level `bin/` directory.

## Decision
`README.md` and `docs/user/*` state that the plugin targets the Claude Code command line, IDE extensions and the Agent SDK, not Claude.ai or Cowork. `claude plugin validate` shows a note, not a warning, for `bin/`, so `--strict` still passes.

## Consequences
Users on unsupported surfaces learn why before installing.

## Alternatives considered
- Say nothing – rejected: installation would fail without explanation.
