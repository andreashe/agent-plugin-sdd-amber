---
name: migrate
description: Upgrades the blueprint format step by step with a backup first, and refreshes the managed block of the rulebook when the plugin ships a newer one. Usually runs by itself; this skill shows the details, retries and handles what needs a person.
when_to_use: Only when the user types /sdd-amber:migrate, usually after a skill or the session start line reported that the blueprint could not be migrated automatically.
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# migrate — upgrade the blueprint format

After a plugin update the session start and the start check of every other skill migrate by themselves. This skill is for the rest: seeing what would change, trying again, and cases that need a person.

## Rules
- The CLI does all the work and the backup. You never edit blueprint files yourself.
- **Do not ask for a confirmation**: the backup makes the change reversible.
- Never run git write operations. Never change anything outside the project root.

## Steps
1. `sdd-amber preflight --skill migrate --json`: no blueprint → stop, point to `/sdd-amber:init`; `too-new` → stop: the blueprint is newer than the plugin, update the plugin.
2. `sdd-amber migrate --dry-run --json`. Show the planned changes in a few lines: format `from` → `to`, each step's `changes`, whether the managed block of `.amber/README.md` is replaced, and `notes`. Result `current`: nothing to do, end. Result `blocked` (a step is missing or fails): show the message and stop; nothing was written.
3. `sdd-amber migrate --json`. It copies `.amber/` (without `.state/` and `inbox/archive/`) to `.amber/.state/backup-<timestamp>/`, applies the steps in order, replaces the managed block of the rulebook, and regenerates what it must.
4. `sdd-amber validate` once to confirm the result.

## End
Report: formats `from` → `to`, the **backup path** (`backup`), the changes made, and the notes. If `noteFile` is set (`.amber/inbox/migrate-<date>.md`), say that ambiguous points were written to the inbox and recommend `/sdd-amber:resolve`. How to roll back: copy the backup folder's contents back over `.amber/`. Last: `sdd-amber last-run --skill migrate --result <ok|blocked> --summary "<summary>"`.
