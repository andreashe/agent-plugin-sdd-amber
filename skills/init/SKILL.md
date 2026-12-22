---
name: init
description: Creates the .amber/ blueprint of a project from templates, stores the detected test setup and adds the CLAUDE.md/AGENTS.md reference blocks. Needs no arguments and asks nothing. Safe to run again (adds only what is missing).
when_to_use: At the start of using sdd-amber in a new or existing project, or to repair a blueprint with missing standard files. Started by the user only.
argument-hint: [project description]
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# init — set up the blueprint

## The most important rules (keep them even after compaction)
- **No arguments, no questions.** `init` does not need to know anything about the project: it creates the standard files and stops. Never ask for a description, areas, a test command or trust. Areas and details come later, from `.amber/inbox/requests.md` and `/sdd-amber:resolve`. An optional argument text is only used as the description in `overview.md`.
- **First action:** `sdd-amber preflight --skill init --json`. Never create `.amber/` or its files by hand: `sdd-amber init-blueprint` does it deterministically. Never overwrite an existing file.
- **Idempotent:** running `init` twice changes nothing; with an existing `.amber/` it only adds what is missing.
- A refused permission to run `sdd-amber` is an operator error: say so clearly (allow `Bash(sdd-amber *)`) and stop.
- Never perform git write operations. Never change files outside the project root.

## Steps
1. `sdd-amber preflight --skill init --json`:
   - `python.ok` false → stop: a Python 3.9+ interpreter is needed.
   - `blueprint.formatCheck` `too-new` → stop: the plugin must be updated. `needs-migrate` (an automatic migration was not possible) → stop and point to `/sdd-amber:migrate`.
   - `referenceBlock.rulebookImport` false while a blueprint exists → read `.amber/README.md` once; otherwise do not read it.
2. Run **one** command, depending on `blueprint.found`:
   - not found: `sdd-amber init-blueprint --json` (add `--description "<argument text>"` only when the user typed one);
   - found: `sdd-amber init-blueprint --repair --json` (adds only missing standard files, blocks and `requests.md`).
   The command creates `.amber/` (rulebook, `amber.json`, `.gitignore`, `behavior/overview.md`, the standard areas `data`, `api`, `integrations`, the six layers, `inbox/requests.md`, the empty import folder `rebuild/import/`) and the reference blocks in `CLAUDE.md` and `AGENTS.md`. It also stores the test command and test paths **when the project files show them** (for example `go.mod`, `package.json`) and records command trust for them, without asking. When nothing is detected, nothing is stored; `/sdd-amber:implement` chooses the test setup later from the language in `layers/tech`.
3. (`init-blueprint` already reported its progress.) `sdd-amber validate`, then `sdd-amber index` and `sdd-amber status --write`. Report problems; do not fix them by hand unless the message names the fix.

## Finish
1. Summary in a few lines: what was created or repaired, and the test setup if one was stored (the output says so).
2. Tell the user, always:
   - **New wishes go into `.amber/inbox/requests.md`, then run `/sdd-amber:resolve`**, then `/sdd-amber:implement`.
   - `/sdd-amber:presets` installs standard practices (docs, linting); for an existing codebase `/sdd-amber:extract` recovers rules from code and history.
   - Only when `.amber/rebuild/import/` (or a folder in it) contains a `manifest.json`: the project is meant for a rebuild, so the next step is `/sdd-amber:rebuild-import` instead of a first wish. Otherwise mention in one line that this folder is only for rebuilding another sdd-amber project here.
3. `sdd-amber last-run --skill init --result <ok|partial|blocked> --summary "<summary>" --changed <references as `kind:id`, e.g. `file:CLAUDE.md`>`.
4. End with the next step: write the first wish into `.amber/inbox/requests.md` (or `/sdd-amber:rebuild-import`, see above).
