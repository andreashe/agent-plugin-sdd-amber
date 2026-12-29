# D00145 – The repository keeps its CLAUDE.md and accepts one validation warning

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: integrations-8, integrations-30, operations-2, operations-7

## Context
The plugin is developed with its own blueprint and therefore needs a `CLAUDE.md` in its root. The strict validation reports it as a warning and then fails. The old release rule also asked for test runs on three systems, which nobody did.

## Decision
The normal validation must pass, with this one warning at most. Before a release the test suite passes on the machine of the release, and the documentation names the systems on which it was run. The minimum Claude Code version stays the tested one, and the reference integration ships with its list of points that were never checked against real services.

## Consequences
Strict validation cannot be used as a gate. Linux and macOS are supported by design but not covered by a test run until somebody does one.

## Alternatives considered
- Remove `CLAUDE.md`: rejected, the rules would no longer be loaded while working on the plugin.
- Publish from a cleaned copy: rejected, more effort for a warning without effect on users.
