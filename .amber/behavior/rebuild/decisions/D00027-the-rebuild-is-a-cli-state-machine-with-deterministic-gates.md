# D00027 – The rebuild is a CLI state machine with deterministic gates

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: rebuild-1

## Context
A rebuild is long, the conversation will be compacted, and after compaction only the beginning of a skill text is still available. A model-held phase plan would be lost mid-run.

## Decision
The phase logic is a state machine in the command-line program, stored in `.amber/rebuild-state.json`. The skill contains only a short loop: `rebuild next`, start the named agent, `rebuild advance`. Only the CLI moves the state, and each step has a deterministic gate. After the configured attempts a step is blocked.

## Consequences
The main conversation does no rebuild work. An interrupted run resumes from the state file. 'All tests must fail' became a checkable red proof.

## Alternatives considered
- Phase plan held in the skill text – rejected: cut after compaction (section 13.1, row 5.10).
