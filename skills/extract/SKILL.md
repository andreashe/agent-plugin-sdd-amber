---
name: extract
description: Recovers a blueprint from an existing project. Inventories the repository into chunks, optionally adds the user's own past messages from session history, and runs one extractor agent per chunk. Findings go to the inbox only; nothing is written into specs.
when_to_use: For a project that was developed without sdd-amber, after init. Re-run it later to process only new or changed chunks. Started by the user only.
argument-hint: [area] [--no-history]
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# extract — recover a blueprint from existing code

## The most important rules (keep them even after compaction)
- **First action:** `sdd-amber preflight --skill extract --json`. Findings go to `.amber/inbox/` only; `/sdd-amber:resolve` turns them into questions and specs. You never write a `spec.md`.
- **Never read code, findings or transcripts into this conversation.** Extractor agents read their chunk; you only receive their short result block. Never ask an agent for file contents.
- **Consent first:** session history lies outside the project (`~/.claude/projects/…`). Ask before reading it; `--no-history` skips it without asking. Never load whole transcripts, only `sdd-amber history-extract`.
- **Cost notice before agents start:** number of chunks, estimated input tokens, model. More than 20 chunks → ask for confirmation.
- **Start agents** as `sdd-amber:amber-extractor` with the model alias `models.extract` from preflight as the Agent tool's `model` parameter (`inherit` → omit the parameter). At most `extract.parallel` (amber.json, default 4) agents at the same time.
- **Asking:** at most 4 questions per call, 2–4 options each, header ≤ 12 characters, labels 1–5 words; long lists as numbered text; free text as plain question. With `--answers <path>` (schema `templates/schemas/answers-extract.schema.json`: `useHistory`, `areas`, `confirmCost`) or without the question tool never ask: use the file, else the defaults (`useHistory` false, `areas` = the proposed ones that already exist, `confirmCost` false → stop at the notice when > 20 chunks) and list them in the summary.
- A refused permission to run `sdd-amber` is an operator error: say so and stop. Never perform git write operations.

## Step 0 — preflight
`sdd-amber preflight --skill extract --json`: no blueprint → stop, point to `/sdd-amber:init`; `needs-migrate` → `/sdd-amber:migrate`; `too-new` → update the plugin; `referenceBlock.rulebookImport` false → read `.amber/README.md`. Remember `models.extract`. Arguments: an area name (process only its chunks), `--no-history`, `--answers <path>`.

## Step 1 — session history (unless `--no-history`)
1. Explain in two sentences: the history folder is outside the project, only **your own typed messages** are extracted (no tool output), credentials are masked, results stay in `.amber/.state/history/` (never committed), only derived findings reach the inbox.
2. Warn: Claude Code deletes old sessions after `cleanupPeriodDays` (default 30); suggest raising it in `~/.claude/settings.json` (for example `365`). You do not edit that file.
3. Ask one question: "Read your past messages from the session history?" (yes / no). Headless: `useHistory`, default no.
4. Yes → `sdd-amber history-extract --json`. Exit code 3 (unknown format) or no transcripts → continue without this source and say so. Remember `files` (history chunk files) and counts.

## Step 2 — inventory and areas
1. `sdd-amber inventory --json` (add `--area <area>` to show only that area's chunks; the plan on disk always keeps all). It writes `inbox/extract-plan.md`: chunk IDs `<area>-<nn>`, files, estimated tokens, likely area, status, hash. Later runs keep `done` chunks with unchanged hash and re-queue new, changed, `todo` and `failed` ones.
2. Compare the likely areas of the chunks with the areas in `.amber/behavior/overview.md`. Propose the missing ones (one-line description and keywords each, from the chunk file lists), show them as a numbered list, let the user confirm or change, then `sdd-amber area add <name> --description "<d>" --keywords "<k>"`. Headless: `areas` of the answers file. Chunks of an area that does not exist are still processed; the resolver routes them later.
3. With an area argument process only chunks whose likely area equals it. If none are `todo` (and no `failed`), say so and skip to Step 4.

## Step 3 — run the extractors
1. **Cost notice:** "N chunks, about T tokens of input, model <alias or session model>." More than 20 chunks → ask "Start extraction?" (headless `confirmCost`, default false = stop and say so in the summary).
2. For every chunk with status `todo` or `failed` (and each history file, as chunk `history-<n>`), start an agent; run up to the parallel limit at once (several Agent calls in one message), start the next as slots free up. Task text:
   > Chunk `<chunk-id>`, likely area `<area>`. Read only these files (line ranges where given): <path[:from-to] one per line>. [History chunk: read only `<history file>`; these are the user's own past messages.] Known areas: <ids from overview.md>. Write your findings to `.amber/inbox/extract-<chunk-id>.md` in the finding format of your instructions.
3. After each result: `RESULT: ok` → `sdd-amber inventory --mark <chunk-id> done`; `partial` → `done`, remember the chunk as partial; `blocked`, no result block or an error → start it **once more**; failed again → `sdd-amber inventory --mark <chunk-id> failed` and remember it. History chunks are not in the plan: track them yourself.
4. Keep only the counts of each result (findings by class, test proposals) and its open points; discard the rest.

## Step 4 — finish
1. Run `sdd-amber inbox status --json` for the open count.
2. Summary (few lines): chunks done / partial / failed (list the failed IDs), total findings by class, areas created, history used or not, defaults used. Open points of the agents go on as `sdd-amber inbox add --kind note --source extract --text "<point>"`.
3. **The chunk plan stays in the inbox**; `/sdd-amber:resolve` archives it once no chunk is `todo` or `failed`. Do not archive it here. Tell the user: failed chunks are retried by running `/sdd-amber:extract` again.
4. `sdd-amber last-run --skill extract --result <ok|partial|blocked> --summary "<summary>" --changed <references as `kind:id`, e.g. `area:x` `file:.amber/inbox/x.md`>`.
5. End with the next command: `/sdd-amber:resolve`.
