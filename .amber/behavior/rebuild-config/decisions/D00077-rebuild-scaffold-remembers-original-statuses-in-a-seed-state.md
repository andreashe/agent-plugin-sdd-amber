# D00077 – rebuild scaffold remembers original statuses in a seed state file

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: rebuild-config-16

## Context
`rebuild scaffold` must remember the original status and Since of every reset rule in `rebuild-state.json`, but the run state is created only by the first `rebuild next` from `rebuild.md` (rebuild-4), and the state schema requires a run status.

## Decision
The scaffold writes a seed: `rebuild-state.json` with `schema`, `schemaVersion`, `kind` and `originalStatus`, without a `state` key. A file without `state` is not a run: `rebuild next` creates the run from `rebuild.md` and takes `originalStatus` from the seed; status, `lock-tests off` and the run views treat the seed as no run.

## Consequences
The guard (policy D) must test for `state == running`, which a seed never has. The originals travel with the committed target.

## Alternatives considered
- A separate file for the originals: rejected, the specification names rebuild-state.json.
- Writing a full paused state at scaffold time: rejected, `rebuild next` would report a paused run instead of creating it.
