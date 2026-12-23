---
name: extract
description: Recovers a blueprint from an existing project. Inventories the repository into chunks, optionally adds the user's own past messages from session history, and runs one extractor agent per chunk. Findings go to the inbox only; nothing is written into specs.
when_to_use: For a project that was developed without sdd-amber, after init. Re-run it later to process only new or changed chunks. Started by the user only.
argument-hint: [area] [--history]
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# extract — recover a blueprint from existing code

## The most important rules (keep them even after compaction)
- **First action:** `sdd-amber preflight --skill extract --json`. Findings go to `.amber/inbox/` only; `/sdd-amber:resolve` decides them without asking and writes the specs. You never write a `spec.md`.
- **Never read code, findings or transcripts into this conversation.** Extractor agents read their chunk; you only receive their short result block. Never ask an agent for file contents.
- **No questions.** The session history lies outside the project (`~/.claude/projects/…`), so it is read only when the user typed `--history` (consent by argument); without it, or with `--no-history`, it is skipped. Never load whole transcripts, only `sdd-amber history-extract`.
- **Cost notice before agents start:** number of chunks, estimated input tokens, model. It is information only; extraction starts without confirmation.
- **Start agents** as `sdd-amber:amber-extractor` with the model alias `models.extract` from preflight as the Agent tool's `model` parameter (`inherit` → omit the parameter). At most `extract.parallel` (amber.json, default 4) agents at the same time.
- **Answers file:** `--answers <path>` (schema `templates/schemas/answers-extract.schema.json`: `useHistory`, `areas`, `confirmCost`) is an optional input like the arguments; the skill never asks. Defaults are listed in the summary.
- A refused permission to run `sdd-amber` is an operator error: say so and stop. Never perform git write operations.

## Step 0 — preflight
`sdd-amber preflight --skill extract --json`: no blueprint → stop, point to `/sdd-amber:init`; `needs-migrate` → `/sdd-amber:migrate`; `too-new` → update the plugin; `referenceBlock.rulebookImport` false → read `.amber/README.md`. Remember `models.extract`. Arguments: an area name (process only its chunks), `--history` (read the session history), `--answers <path>`.

## Step 1 — session history (unless `--no-history`)
`sdd-amber phase step history` (progress for other applications; never fails the skill).
1. Explain in two sentences: the history folder is outside the project, only **your own typed messages** are extracted (no tool output), credentials are masked, results stay in `.amber/.state/history/` (never committed), only derived findings reach the inbox.
2. Warn: Claude Code deletes old sessions after `cleanupPeriodDays` (default 30); suggest raising it in `~/.claude/settings.json` (for example `365`). You do not edit that file.
3. Use the history only with the argument `--history` (or `useHistory` true in the answers file); otherwise skip this step and say so in the summary.
4. With history → `sdd-amber history-extract --json`. Exit code 3 (unknown format) or no transcripts → continue without this source and say so. Remember `files` (history chunk files) and counts.

## Step 2 — inventory and areas
`sdd-amber phase step inventory` (progress for other applications; never fails the skill).
1. `sdd-amber inventory --json` (add `--area <area>` to show only that area's chunks; the plan on disk always keeps all). It writes `inbox/extract-plan.md`: chunk IDs `<area>-<nn>`, files, estimated tokens, likely area, status, hash. Later runs keep `done` chunks with unchanged hash and re-queue new, changed, `todo` and `failed` ones.
2. Compare the likely areas of the chunks with the areas in `.amber/behavior/overview.md`. Create the missing ones without asking (a short one-line description and keywords each, from the chunk file lists): `sdd-amber area add <name> --description "<d>" --keywords "<k>"`. `areas` of an answers file overrides the proposal. Chunks of an area that does not exist are still processed; the resolver routes them later.
3. With an area argument process only chunks whose likely area equals it. If none are `todo` (and no `failed`), say so and skip to Step 4.

## Step 3 — run the extractors
`sdd-amber phase step extract` (progress for other applications; never fails the skill).
1. **Cost notice:** "N chunks, about T tokens of input, model <alias or session model>." Start at once, however many chunks there are; the notice is only shown.
2. For every chunk with status `todo` or `failed` (and each history file, as chunk `history-<n>`), start an agent; run up to the parallel limit at once (several Agent calls in one message), start the next as slots free up. Task text:
   > Chunk `<chunk-id>`, likely area `<area>`. Read only these files (line ranges where given): <path[:from-to] one per line>. [History chunk: read only `<history file>`; these are the user's own past messages.] Known areas: <ids from overview.md>. Write your findings to `.amber/inbox/extract-<chunk-id>.md` in the finding format of your instructions.
3. After each result: `RESULT: ok` → `sdd-amber inventory --mark <chunk-id> done`; `partial` → `done`, remember the chunk as partial; `blocked`, no result block or an error → start it **once more**; failed again → `sdd-amber inventory --mark <chunk-id> failed` and remember it. History chunks are not in the plan: track them yourself.
4. Keep only the counts of each result (findings by class, test proposals) and its open points; discard the rest.

## Step 4 — finish
`sdd-amber phase step finish` (progress for other applications; never fails the skill).
1. Run `sdd-amber inbox status --json --exit-zero` for the open count.
2. Summary (few lines): chunks done / partial / failed (list the failed IDs), total findings by class, areas created, history used or not, defaults used. Open points of the agents go on as `sdd-amber inbox add --kind note --source extract --text "<point>"`.
3. **The chunk plan stays in the inbox**; `/sdd-amber:resolve` archives it once no chunk is `todo` or `failed`. Do not archive it here. Tell the user: failed chunks are retried by running `/sdd-amber:extract` again.
4. `sdd-amber last-run --skill extract --result <ok|partial|blocked> --summary "<summary>" --changed <references as `kind:id`, e.g. `area:x` `file:.amber/inbox/x.md`>`.
5. End with the next command: `/sdd-amber:resolve`.
