# D00051 – Explicit `setting_sources=["project"]` in the AgentCore example

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: integrations-19

## Context
Verified in B01 (V9): an omitted `setting_sources` loads user, project and local settings, so user-level and managed settings could leak host configuration into the container.

## Decision
The example passes `setting_sources=["project"]`, a `disallowed_tools` list for network tools and git writes, and sets `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`. It verifies that `sdd-amber` appears in the SDK's init message and fails the request otherwise.

## Consequences
The project's `CLAUDE.md` (and the rulebook import) still loads; nothing else does.

## Alternatives considered
- Omit the option – rejected: loads more than intended.
