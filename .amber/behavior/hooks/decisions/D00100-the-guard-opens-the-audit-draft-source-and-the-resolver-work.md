# D00100 – The guard opens the audit draft source and the resolver work folder inside the local state folder

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-46, hooks-62, hooks-63, hooks-64

## Context
Path A of `audit new` has the model write the prompt source to `.amber/.state/audit-draft-source.md` (spec 8.4), and the resolver needs work files (D00101). Policy A denied every write under `.amber/.state/**`, so neither could work.

## Decision
Policy A keeps denying `.amber/.state/**` except two exceptions: the file `.amber/.state/audit-draft-source.md` and the folder `.amber/.state/work/**`. Both are open only to the main conversation and to `amber-resolver`; other agents (plugin or not) stay denied. The draft is additionally denied while a run is running (a run never records path-A events); the work folder is covered by policy D for the main conversation during a run. Shell commands that write these files are judged the same way. The old rule hooks-46 is removed; hooks-62 restates it with the exceptions, hooks-63 and hooks-64 add them.

## Consequences
Path A works. Every other file in the state folder stays protected. `audit new` deletes the draft after a feature or feature-change event with the prompt as only source.

## Alternatives considered
- Move the draft out of `.amber/.state/` - rejected: the spec fixes the path.
- Open the whole state folder to the main conversation - rejected: the edit logs and run states must stay script-owned.
