# D00117 – progress.json shows every phase, not only runs

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: status-29, status-30

## Context

`progress.json` was written only by `implement` and `rebuild` runs. During `resolve`, `init` and the other skills other applications could not see what was going on.

## Decision

Every other skill writes `progress.json` too, with `run.kind` set to the skill and its steps in the phase `skill` (each with a `label`). `preflight` begins it with the skill's default steps, `sdd-amber phase step <id>` marks the step the skill starts, `last-run` ends it. While an implement or rebuild run is open the run owns the file and the skill writes nothing; a skill started by another skill (architect inside resolve) keeps the outer progress.

## Consequences

One file to watch for every phase. The progress schema gains the skill kinds, the phase `skill`, an optional `label` and the review counts.

## Alternatives considered

A second file per skill (rejected: other applications would have to watch several files).
