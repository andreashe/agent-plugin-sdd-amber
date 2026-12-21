---
name: init
description: Creates the .amber/ blueprint of a project from templates, proposes the first areas, detects the test setup, records command trust and adds the CLAUDE.md/AGENTS.md reference blocks. Safe to run again (adds only what is missing).
when_to_use: At the start of using sdd-amber in a new or existing project, or to repair a blueprint with missing standard files. Started by the user only.
argument-hint: [project description]
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# init — set up the blueprint

## The most important rules (keep them even after compaction)
- **First action:** `sdd-amber preflight --skill init --json`. Never create `.amber/` or its files by hand: `sdd-amber init-blueprint` and `sdd-amber area add` do it deterministically. Never overwrite an existing file.
- **Idempotent:** running `init` twice changes nothing. With an existing `.amber/` go to "Existing blueprint".
- **Never run a detected command.** `sdd-amber detect` only reads project files. Store values in `.amber/amber.json` only after the user saw them; record trust (`sdd-amber trust`) only after the user confirmed the exact commands.
- **Asking:** the question tool takes at most 4 questions per call, 2–4 options each, header ≤ 12 characters, labels 1–5 words. Longer lists (areas) are shown as numbered text and answered by numbers. Free text (the project description) is a plain question in the conversation, never multiple choice.
- **Headless / answers file:** with `--answers <path>` in the arguments (schema `templates/schemas/answers-init.schema.json`: `description`, `areas`, `testCommand`, `testPaths`, `testReport`, `areaPaths`, `trustCommands`, `addMissing`) or when the question tool is unavailable, never ask. Use the answers file, else the skill argument, else the default named in each step, and list the defaults used in the summary. Never invent a meaning; write an inbox item (`sdd-amber inbox add --text "…" --source resolve`) for unsettled points.
- A refused permission to run `sdd-amber` is an operator error: say so clearly (allow `Bash(sdd-amber *)`) and stop.
- Never perform git write operations. Never change files outside the project root.

## Step 0 — preflight
Run `sdd-amber preflight --skill init --json` and branch on it:
- `python.ok` false → stop and say a Python 3.9+ interpreter is needed.
- `blueprint.formatCheck` `too-new` → stop: the plugin must be updated. `needs-migrate` → stop and point to `/sdd-amber:migrate`.
- `blueprint.found` false → "New blueprint". Otherwise → "Existing blueprint".
- `referenceBlock.rulebookImport` false while a blueprint exists → read `.amber/README.md` yourself before going on; when true, do not read it again.

## New blueprint
1. **Description.** Take it from the skill argument or `description` of the answers file. Otherwise decide new vs. existing project with `sdd-amber inventory --summary --json` (languages, size, structure): for an **existing codebase** read the root `README.md` and write the description yourself from it and the summary (no question); for a **new, empty project** ask one plain question: "Describe the project in one paragraph: what it does and why." Headless without a description: use the folder name and say so.
2. **Create:** `sdd-amber init-blueprint --name "<folder or project name>" --description "<description>" --json`. This writes `.amber/` (rulebook, `amber.json`, `.gitignore`, `behavior/overview.md`, standard areas `data`, `api`, `integrations`, the six layers, `inbox/requests.md`) and the reference blocks in `CLAUDE.md` and `AGENTS.md`.
3. **Areas.** Propose 3–8 *additional* areas (one-line description and keywords each) from the description, the inventory structure or the README; the standard three already exist. Show them as a numbered list and let the user confirm, drop or rename (plain question: "Reply with the numbers to keep, or describe changes"). Create each confirmed one: `sdd-amber area add <name> --description "<d>" --keywords "<k1,k2>"`. Headless default: take `areas` from the answers file, else create none and say so.
4. **Test setup.** `sdd-amber detect --json` → show languages, `testCommand`, `testPaths`, `testReport`, lint tools and `proposedAreaPaths`. When `confidence` is low or a value is missing, ask the user (plain question, or the question tool for a choice between detected candidates). Store the confirmed values in `.amber/amber.json` with the edit tool (`testCommand` as an argument list, `testPaths`, `testReport`, `areaPaths`). Headless default: store only values with `confidence` high; otherwise leave them unset and report it.
5. **Trust.** Show the exact commands now in `amber.json` (`testCommand`, `apiExportCommand`, `lintCheckCommand`, … whichever are set) and ask: "Trust these commands for this project?" If yes: `sdd-amber trust`. Headless default: only when `trustCommands` is `true` in the answers file; otherwise skip and tell the user to run `sdd-amber trust` later.
6. **Verify:** `sdd-amber preflight --skill init --json` must show `referenceBlock.claude` and `.agents` `ok`; if not, run `sdd-amber init-blueprint --repair --json`. Then `sdd-amber validate`, `sdd-amber index` and `sdd-amber status --write`.

## Existing blueprint
1. Do not overwrite anything. Run `sdd-amber validate --json` and `sdd-amber preflight --skill init --json`; list what is missing (standard folders and files, `requests.md`, reference blocks, `.gitignore`) and what validation reports.
2. Ask once: "Add the missing standard files?" (headless: `addMissing` from the answers file, default `false`). If yes run `sdd-amber init-blueprint --repair --json`, then `sdd-amber validate` and `sdd-amber index`.
3. Test setup and trust (steps 4–5 above) only when `testCommand` is unset or trust is `untrusted` and the user agrees.

## Finish
1. Summary in a few lines: what was created or repaired, the areas, the detected test setup, the trust state, defaults used.
2. Tell the user, always: `/sdd-amber:presets` installs standard practices (docs, linting); for an existing codebase `/sdd-amber:extract` recovers rules from code and history; **new wishes go into `.amber/inbox/requests.md`, followed by `/sdd-amber:resolve`**.
3. `sdd-amber last-run --skill init --result <ok|partial|blocked> --summary "<summary>" --changed <references as `kind:id`, e.g. `area:todos` `file:CLAUDE.md`>`.
4. End with the next command, for example `/sdd-amber:presets` or `/sdd-amber:extract`.
