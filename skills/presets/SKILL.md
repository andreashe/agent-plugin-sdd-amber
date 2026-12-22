---
name: presets
description: Lists the available sdd-amber presets (user, team, built-in), installs the selected ones into their layer, shows the setup commands and file copies before running them, and records command trust after confirmation. Safe to run again.
when_to_use: After init or at any later time, to adopt standard practices such as docs-split or linting. Started by the user only.
argument-hint: [preset-name …]
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# presets — install standard practices

## The most important rules (keep them even after compaction)
- **First action:** `sdd-amber preflight --skill presets --json`. The CLI does the file work (`sdd-amber presets install`); you never write layer specs, decisions or `amber.json` entries for presets yourself.
- **Never overwrite or merge.** A layer that already has content, or another version of the preset, becomes a conflict file `inbox/preset-<name>-conflict.md` for `/sdd-amber:resolve`. The plugin never clones or downloads presets.
- **Setup commands and file copies run only after the user saw the exact commands and target paths and confirmed.** `--run-setup` is passed only after that confirmation. Command trust (`sdd-amber trust`) is recorded only after the user confirmed the commands stored in `amber.json`.
- **Asking:** at most 4 questions per call, 2–4 options each, header ≤ 12 characters, labels 1–5 words. A preset list with more than 4 entries is shown as numbered text and answered by numbers. Preset names in the skill arguments skip the selection.
- **Headless / answers file:** with `--answers <path>` (schema `templates/schemas/answers-presets.schema.json`: `presets`, `confirmSetup`, `trustCommands`) or without the question tool, never ask. Defaults: presets = those named in the arguments, `confirmSetup` = `false` (setup stays planned), `trustCommands` = `false`. Report the defaults used in the summary.
- A refused permission to run `sdd-amber` is an operator error: say so clearly (allow `Bash(sdd-amber *)`) and stop. Never perform git write operations.

## Step 0 — preflight
Run `sdd-amber preflight --skill presets --json`:
- no blueprint → stop and point to `/sdd-amber:init`; `needs-migrate` → point to `/sdd-amber:migrate`; `too-new` → the plugin must be updated;
- `referenceBlock.rulebookImport` false → read `.amber/README.md` first.

## Step 1 — choose
1. `sdd-amber presets list --json`. Show a table: name, target layer, version, source (`user`, `team`, `built-in`), description, installed (with installed version), shadowed copies ("shadowed by <source>"), variants listed under their base preset. Entries in `invalid` are shown with their problem and cannot be selected.
2. Selection: preset names from the arguments (or `presets` of the answers file) win. Otherwise ask which to install: up to 4 presets → one multi-select question; more → numbered text, reply with the numbers. Nothing selected → finish with "nothing installed".

## Step 2 — install each selected preset (one at a time)
1. `sdd-amber presets install <name> --dry-run --json`. Act on `action`:
   - `unchanged` → nothing to do ("already installed in this version").
   - `conflict` → run `sdd-amber presets install <name> --json` (it writes only `inbox/preset-<name>-conflict.md`), tell the user why (`reasons`) and that `/sdd-amber:resolve` handles it. Do not retry.
   - `installed` (planned) → continue.
2. Show the plan from the dry run in plain words: the layer that will be filled and the decision that will be recorded ("Adopted from preset"); `amberJson.apply` and, for every entry of `amberJson.replaced`, the old and the new value; for `setup` the exact commands (argument lists as one command line each) with their descriptions; for `files` each target path and whether it will be copied or skipped because it exists. `noLanguage` → say that rules are installed and tools say "none chosen yet"; no question is written. Once a language is known (project files or the `layers/tech` decision) run `sdd-amber presets install <name>` again: it fills in the tools by itself (`action` `completed`).
3. **Confirm.** If `setup` or `files` are non-empty ask: "Run these setup steps and copy these files now?" (options: run now / install the rules only). `amberJson.replaced` non-empty → name the replaced keys in the same question. Headless: `confirmSetup` of the answers file, default `false`.
4. Install: `sdd-amber presets install <name> --run-setup --json` after a "run now"; otherwise `sdd-amber presets install <name> --json` (rules and settings are written, setup stays planned; tell the user the commands to run themselves). Read `setupRun`: a failed command is reported with its exit code and output tail, never retried silently.
5. `trustRequired` true → show the project commands now in `.amber/amber.json` (for example `lintCheckCommand`, `lintRules`) and ask: "Trust these commands for this project?". Yes → `sdd-amber trust`. Headless: only with `trustCommands: true`. Otherwise tell the user to run `sdd-amber trust` after checking them.

## Step 3 — finish
1. `sdd-amber validate` and `sdd-amber index`; mention any error.
2. Summary: per preset one line (installed / unchanged / conflict, decision ID, setup run or planned, files copied or skipped), the trust state, the defaults used.
3. Open conflict files → next step `/sdd-amber:resolve`. Otherwise name the next useful command (`/sdd-amber:extract` for an existing codebase, or writing wishes into `.amber/inbox/requests.md` followed by `/sdd-amber:resolve`).
4. `sdd-amber last-run --skill presets --result <ok|partial|blocked> --summary "<summary>" --changed <references as `kind:id`, e.g. `file:<path>` `decision:D00001`>`.

## Notes
- Running the skill twice with the same selection changes nothing: the second dry run says `unchanged`.
- Presets of the same layer (a variant of an installed base, a different version) are conflicts by design.
- Heavy analysis tools are not run on every edit; their findings may be put into the inbox by `/sdd-amber:review`.
