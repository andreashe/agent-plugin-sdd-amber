# D00103 – Root CLAUDE.md is kept for dogfooding although validate --strict warns

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: integrations-7

## Context
The plugin's own repository is also an sdd-amber project (spec 2 step 3, spec 3.10), so it needs a root CLAUDE.md with the reference block. `claude plugin validate . --strict` reports one warning for a CLAUDE.md at the plugin root: it is not loaded as plugin context.

## Decision
Keep the root CLAUDE.md. The warning is accepted; `--strict` therefore ends with 'Validation failed' for this warning alone. The validator offers no exclusion. Open question for the user (see the open questions file in the inbox).

## Consequences
A publisher who needs a clean `--strict` run must move the dogfooding files out of the shipped folder (for example publish from a subfolder or a release branch without CLAUDE.md).

## Alternatives considered
- Remove CLAUDE.md and keep only AGENTS.md - rejected: the plugin could not maintain its own blueprint through Claude Code.
- Publish from a clean subfolder - not done now, left to the user.
