---
name: rebuild-import
description: Prepares a new project for a rebuild from the export in .amber/rebuild/import/. Shows the detected technology, asks once what should change (or everything as it was), then sets up the blueprint and rebuild.md by itself.
when_to_use: Only when the user types /sdd-amber:rebuild-import in the new project, after /sdd-amber:init and after copying an export into .amber/rebuild/import/. Headless with --answers <file>.
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# rebuild-import — prepare the rebuild in the new project

## Rules (keep after compaction)
- Runs in the **new project**. The old project is not needed any more.
- **One question** (what should change), then **ask nothing more**. The only other question is allowed before it: replacing a blueprint that already has content.
- The CLI does the work. You write nothing under `.amber/` yourself. Never run git write operations.
- Do not explain layers, statuses or models to the user unless asked. Speak of "what stays" and "what changes".

## Steps
1. `sdd-amber preflight --skill rebuild-import --json`: no blueprint → stop: "run `/sdd-amber:init` here first, then copy the export into `.amber/rebuild/import/`"; `proceed.allowed` false → stop with `proceed.reason`.
2. `sdd-amber phase step check`, then `sdd-amber rebuild import --check --json`. On an error show its `message` (it names the steps) and end. Error codes: `import-empty`, `import-ambiguous`, `import-invalid`, `import-too-new`, `import-same-project`, `import-run-exists`.
3. `project.empty` is false → the project already has rules, decisions or events of its own. Ask with the question tool: *Replace (a backup is made first)* or *Stop*. Stop → end, nothing changed.
4. `sdd-amber phase step question`. Show what was found: name and version of the old project, then the `aspects` as a numbered list with `title` and `current` (when `current` is null, one or two short rules from `rules`, else "not recognised"). Ask with the question tool:
   - **Everything as it was** — same technology, same design, same everything.
   - **Choose what changes** — the user picks from the list.
5. Only for "Choose what changes": ask for one line of text, with an example made from the real list: `1 Node.js, 2 Fastify, 4` (number, then the wish; a number alone lets the architect decide). Map the numbers to aspect `id`s. A line that names no aspect of the list → say so once and ask for the line again. A wish about **behavior** (a new function, a changed rule) is not an aspect: say that it belongs in `.amber/inbox/requests.md` and go on without it.
6. `sdd-amber phase step import`, then `sdd-amber rebuild import --json`, plus one `--change "<id>=<wish>"` per chosen aspect (`--change <id>` without a wish), plus `--replace` when chosen in step 3. Put a wish in double quotes and leave out the characters `"`, `$`, `` ` `` and `\`. An error changed nothing: show the message and end.

## Headless: `--answers <file>`
Schema `templates/schemas/answers-rebuild-import.schema.json`: `change` (aspect `id` → wish or `null`), `replace`, `models`, `oldCode`, `buildOrder`, `pauseAfterArchitect`, `reviewAtEnd`; every key is optional. Skip the questions and run `sdd-amber rebuild import --answers <file> --json`. Without the question tool and without answers: everything as it was; a project with content is not replaced.

## End
Write a short summary from the result:
1. What stays and what changes, with the wishes. The backup path when `backup` is set.
2. The `defaults` in one or two lines, and that they can be changed in `.amber/rebuild.md` before the start.
3. **Next**, from `next`, always with these three points: more material may be put into `.amber/rebuild/import/` now; new behavior goes into `.amber/inbox/requests.md` followed by `/sdd-amber:resolve`; then run **`/sdd-amber:rebuild`** in this project. Mention that a permission mode that accepts file edits saves many prompts.

Last: `sdd-amber last-run --skill rebuild-import --result <ok|blocked|stopped> --summary "<summary>" --changed file:.amber/rebuild.md`.
