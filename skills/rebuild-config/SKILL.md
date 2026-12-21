---
name: rebuild-config
description: Interactively configures a rebuild (layers, shortcuts, models per phase, old-code use, target, build order, pause, review), writes .amber/rebuild.md and creates the rebuild target directory with a copy of the blueprint. Runs in the source project.
when_to_use: Only when the user types /sdd-amber:rebuild-config in the source project to prepare /sdd-amber:rebuild. Headless with --answers <file>.
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# rebuild-config — configure a rebuild

## Rules (keep after compaction)
- Runs in the **source project**, never in a target. Never overwrite old code; never run git write operations.
- Only this skill (the main conversation) asks questions, with the question tool: at most 4 questions per call, 2–4 options each; longer lists as numbered text and ask for numbers; free text (target path) as a plain question. Never invent an answer about meaning.
- The CLI does the work: `rebuild config --check`, `rebuild config --from`, `rebuild scaffold`. You write nothing under `.amber/` yourself.

## Start
`sdd-amber preflight --skill rebuild-config --json`: no blueprint → `/sdd-amber:init`; `needs-migrate` → `/sdd-amber:migrate`; `too-new` → update the plugin; rulebook import missing → read `.amber/README.md`. If `run.inProgress`, stop: a run is in progress here. If `.amber/rebuild.md` exists with a finished target, ask before overwriting it.

## Step 1 — preconditions
`sdd-amber rebuild config --check --json`. Fields: `stop`, `errors`, `inbox` (`state`, `open`, `items`), `rulesWithoutTest`, `reviewRules`, `shortcuts` (`rules`, `decisions`), `proposal` (`layers`, `buildOrder`), `note`.
- `stop` is set because of validation errors → show them and stop (`/sdd-amber:status`, fix, run again).
- Inbox not empty → stop and recommend `/sdd-amber:resolve`; offer "continue anyway" (question tool). Choosing it sets `inboxOverride: true` (the open items are listed in the rebuild report). Run `--check` again after the user answers; it must then not stop.
- **Informational, no question:** show the number of rules without a test and of `Verify: review` rules (a few IDs), and explain that behavior without a test or golden file cannot be verified mechanically in a rebuild. The user decides whether to continue.

## Step 2 — the eight questions
Ask in batches of up to four. Show `proposal` as the defaults.
1. **Layers:** for each layer in `proposal.layers` *keep* or *free* (`behavior` is always kept). Recommended: `tech` free, the rest keep. One question per layer, in batches; more than four layers → several calls.
2. **Shortcuts:** list the rules and decisions with status `shortcut` in areas and layers set to *keep*. None → skip. Options: *keep all as they are* or *stop* (write the desired behavior into the inbox, run `resolve` first → end here). Shortcuts in *free* layers need no question.
3. **Models per phase** `architect`, `judge`, `tests`, `implement`, `verify`, `review`; aliases `haiku`, `sonnet`, `opus`, `fable`, `inherit` (the session's model). Recommend the expensive model for architecture only (e.g. architect `opus`, review `opus`, the rest `sonnet`). Six items: ask in two calls or as a numbered text list and take the answer as a line.
4. **Old code:** *reference only* (default; only the architect may read it) or *not at all*. Never a template.
5. **Target location:** a new directory next to the project (recommended, e.g. `../<project>-rebuild`) or a separate folder inside the same repository. It must not exist or be empty and must not contain the source project; never the source itself.
6. **Build order:** show `proposal.buildOrder` (data and areas others depend on first; `api` and `integrations` late; areas with "Not applicable" specs and no rules are left out). The user may reorder; ask only if they want a change.
7. **Pause after architecture** for human review: yes/no (recommend yes for the first rebuild).
8. **Run review at the end:** yes/no.

## Step 3 — confirm and create
1. Show the summary: layers, models, old code, target (absolute), build order, pause, review, shortcuts, inbox override. Ask: create now / change / cancel.
2. Write the answers as one JSON document of schema `rebuild-config` (`templates/schemas/rebuild-config.schema.json`: `layers`, `models`, `options` {`source` = the project root, `oldCode`, `target`, `pauseAfterArchitect`, `reviewAtEnd`, `shortcuts: "keep"`, `inboxOverride`}, `buildOrder`) to a temporary file outside `.amber/` (OS temp folder) and run `sdd-amber rebuild config --from <file> --json`. It re-runs the preconditions and writes `.amber/rebuild.md`. A failure (invalid target, unknown key) → show the message, ask again for that item only.
3. `sdd-amber rebuild scaffold --json`. It creates the target: blueprint copy without inbox contents and `.state/`, `audit/`, `CHANGELOG.md`, reference blocks, all `implemented`/`shortcut` rules reset to `planned` (original status remembered), technology settings cleared when `tech` is free; no code, tests or docs.

## Headless: `--answers <file>`
JSON per `templates/schemas/answers-rebuild-config.schema.json` (`layers`, `models`, `target` required; `shortcuts`, `oldCode`, `buildOrder`, `pauseAfterArchitect`, `reviewAtEnd`, `inboxOverride`, `confirm`). Without the question tool: take the answers; defaults for missing keys: `oldCode` reference-only, `buildOrder` = `proposal.buildOrder`, pause yes, review yes, `shortcuts` keep, `inboxOverride` false. `shortcuts: "stop"` or `confirm: false` → write nothing, report why. Say in the summary which defaults were used. Same preconditions apply; a non-empty inbox without `inboxOverride: true` stops.

## End — how to start (always print these four)
From `rebuild scaffold`'s `start` list:
1. make sure the plugin is enabled for the target directory (automatic with user-scope install);
2. open a new Claude Code session **in the target directory** (`claude --add-dir <source>` if old code is reference-only);
3. recommended: a permission mode that accepts file edits (the rebuild writes many files; see `docs/user/workflow-rebuild.md`);
4. run `/sdd-amber:rebuild`.
Plus a short summary of what was created (target path, number of rules reset). Last: `sdd-amber last-run --skill rebuild-config --result <ok|blocked|stopped> --summary "<summary>" --changed .amber/rebuild.md`.
