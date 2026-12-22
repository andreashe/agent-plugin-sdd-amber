# D00096 – implement start runs the guard self-test before every start and resume

- Status: superseded by D00107
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: implement-19, hooks-46

## Context
B09 left open whether `implement` runs the guard self-test of rebuild phase 0. The progress phase table (section 8.6.1) lists "guard self-test" under `setup` for both run kinds, and an implement run relies on the guard just like a rebuild: during the run only the named agent writes, and the implementer may not touch tests.

## Decision
Yes. The implement skill tries to write `.amber/.guard-canary` before every `sdd-amber implement start` (start and resume). `implement start` checks first: if the canary exists, the hooks did not deny the write, so the CLI deletes the file and refuses with the error `guard-inactive` (exit code 1) and the same explanation as the rebuild. The check is part of `0 setup`, which `start` carries out; no extra step or `advance` call is needed.

## Consequences
B13 must add the canary attempt to `skills/implement/SKILL.md` before each `implement start`. Without the attempt the check passes without proof, the same limit as in the rebuild.

## Alternatives considered
- A separate setup step that waits for `advance` – rejected: changes the step list and loop of B09 for no extra safety.
- No self-test – rejected: an implement run without active hooks would have no test protection while the green step runs.
