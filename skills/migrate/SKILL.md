---
name: migrate
description: Upgrades the blueprint format step by step with a backup first, and refreshes the managed block of the rulebook when the plugin ships a newer one. Run it when the plugin reports an outdated blueprint.
when_to_use: Only when the user types /sdd-amber:migrate, usually after another skill or the session start line reported that the blueprint needs migrating.
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# migrate — upgrade the blueprint format

## Rules
- The CLI does all the work and the backup. You never edit blueprint files yourself.
- Never run git write operations. Never change anything outside the project root.

## Steps
1. `sdd-amber preflight --skill migrate --json`: no blueprint → stop, point to `/sdd-amber:init`; `too-new` → stop: the blueprint is newer than the plugin, update the plugin. `ok` and the rulebook current → say so and end (the dry run below confirms).
2. `sdd-amber migrate --dry-run --json`. Show the user the planned changes: format `from` → `to`, each step's `changes`, whether the managed block of `.amber/README.md` would be replaced, and `notes`. Result `current`: nothing to do, end. Result `blocked` (a step is missing or fails): show the message and stop; nothing was written.
3. Ask the user to confirm (question tool: apply / stop). Without the question tool (non-interactive), apply and say so in the summary.
4. `sdd-amber migrate --json`. It copies `.amber/` (without `.state/` and `inbox/archive/`) to `.amber/.state/backup-<timestamp>/`, applies the steps in order, replaces the managed block of the rulebook, and regenerates what it must.
5. `sdd-amber validate` once to confirm the result.

## End
Report: formats `from` → `to`, the **backup path** (`backup`), the changes made, and the notes. If `noteFile` is set (`.amber/inbox/migrate-<date>.md`), list that ambiguous points were written to the inbox and recommend `/sdd-amber:resolve`. How to roll back: copy the backup folder's contents back over `.amber/`. Last: `sdd-amber last-run --skill migrate --result <ok|blocked> --summary "<summary>"`.
