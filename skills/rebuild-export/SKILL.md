---
name: rebuild-export
description: Collects everything a rebuild needs (blueprint, decisions, audit trail, changelog, open inbox items, detected technology) in one folder, .amber/rebuild/export/, ready to be copied into a new project. Asks no question.
when_to_use: Only when the user types /sdd-amber:rebuild-export in the old project, as the first step of a rebuild in a new project.
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# rebuild-export — hand the blueprint over to a new project

## Rules (keep after compaction)
- Runs in the **old project**. It changes nothing there except the folder `.amber/rebuild/export/`, stale generated indexes and format repairs (below).
- **No questions**, except when a repair needs a decision about content.
- The CLI writes the export. Never copy files into the export folder yourself and never edit its content. Never run git write operations.

## Steps
1. `sdd-amber preflight --skill rebuild-export --json`: no blueprint → stop, point to `/sdd-amber:init`; `proceed.allowed` false → stop with `proceed.reason`. `migrated` set → mention it in one line.
2. `sdd-amber phase step export`, then `sdd-amber rebuild export --json`.
3. `result` is `stop`: nothing was written. `stop` says why, `errors` lists validation errors with `path`, `line` and `message`.
   - A run is active → tell the user to finish or pause it, and end.
   - **Format damage** → repair it yourself **without asking**: read the file, change only the damaged characters, run the export again. Format damage is anything whose repair does not change a meaning: a stray character before a title or header line, a broken table separator, a missing marker or empty heading, a wrong blank. Repairing the form of a decision record is not rewriting the decision.
   - The repair would need a **decision about content** (two rules with one ID, a missing decision, contradicting statuses) → show the place and what is wrong, ask the user which way is right, apply the answer, export again.
   - Stop after three rounds and list what is left.
4. `result` is `ok`: read the fields `path`, `aspects`, `openInbox`, `rulesWithoutTest`, `reviewRules`, `shortcuts`.

## End
Write a short summary in this order:
1. The folder (`path`, absolute) and that it holds everything the new project needs.
2. **Name every repair** (file, line, before → after). Leave this out when there was none.
3. The detected aspects, one line each.
4. For information, one line each and only when not zero: open inbox items (they travel with the export), rules without a test and rules verified by review only (a script cannot check them in the rebuild), shortcuts (kept as they are). None of them is a reason to stop.
5. **Next steps**, always complete and with the project in which each happens:
   1. Create an empty folder for the new project and open Claude Code **there**.
   2. New project: `/sdd-amber:init`.
   3. Copy the **content** of `<path>` into `.amber/rebuild/import/` of the new project. No other file is needed.
   4. New project: `/sdd-amber:rebuild-import`.

Last: `sdd-amber last-run --skill rebuild-export --result <ok|blocked> --summary "<summary>" --changed file:.amber/rebuild/export`.
