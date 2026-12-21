# D00095 – The guard reads run state and the test lock directly; an unreadable state is no run and the test guard switch covers policies B and C

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-47, hooks-5, hooks-57, hooks-9

## Context
The guard runs on every tool call it is registered for. `runs.live.guard_info` loads the run engine and the schema validator. Section 6.5 does not say what happens when a state file is unreadable, nor whether the `testGuard` switch also affects the test writer's "never locked files" limit.

## Decision
The guard reads `rebuild-state.json`, `implement-state.json` and `.lock-tests` itself with plain JSON and text reads, only when a policy needs them. An unreadable state file counts as no run (the run commands fail on it anyway, and the file is script-owned, so a fail-closed guard could not be repaired from inside the session). `hooks.testGuard: false` switches the test lock off everywhere: policy B and the locked-file limits of test writer and implementer; their `testPaths` limits stay.

## Consequences
The guard adds only a few milliseconds of Python work beyond the process start. Switching the test guard off weakens a rebuild; its fingerprint gates still detect changed tests.

## Alternatives considered
- Call `runs.live.guard_info` – rejected: loads the engine and the validator on every call.
- Treat an unreadable state as running – rejected: would lock the session with no way out but manual file deletion.
