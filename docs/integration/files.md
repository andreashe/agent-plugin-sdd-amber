# The JSON files

Reading a file costs nothing and needs no Python. The plugin keeps a handful of JSON files up to date; this page says which file answers which question and what each file contains. Paths are relative to the project root (the folder with `.amber/`).

## Which file for which question

| Question | File | Field |
|---|---|---|
| Must a human answer or do something? What is the next step? | `.amber/status.json` | `nextAction` |
| Is the blueprint valid, trusted, current? | `.amber/status.json` | `blueprint` |
| How many rules are planned / implemented / without test? | `.amber/status.json` | `rules` |
| Is a run going? Paused? | `.amber/status.json` | `runs` |
| Which questions are open, and with which options? | `.amber/inbox/status.json` | `questions` |
| Is anything in the inbox waiting for `resolve`? | `.amber/inbox/status.json` | `state`, `items` |
| Is feature E00002 done? Which requirement is missing? | `.amber/audit/index.json` | `features` |
| Why was this architecture chosen? | `.amber/audit/index.json` | `architecture` |
| Which rule came from which wish? | `.amber/audit/index.json` | `features[].requirements`, `rules[].requirements` |
| What changed since I last looked? | `.amber/.state/log.jsonl` | new lines |
| How far is the build, and when will it be done? | `.amber/progress.json` | `percent`, `current`, `estimate` |
| What did the last `resolve` run do? | `.amber/.state/last-run/resolve.json` | `result`, `summary` |
| Is the run state healthy? | `.amber/rebuild-state.json` / `.amber/.state/implement-state.json` | `state`, `reason` |

| File | Written by | Committed | Schema |
|---|---|---|---|
| `.amber/status.json` | CLI, skills, hooks | no | `sdd-amber/status` |
| `.amber/inbox/status.json` | CLI, hooks | no | `sdd-amber/inbox-status` |
| `.amber/audit/index.json` | `index` and every command that creates an event | **yes** | `sdd-amber/audit-index` |
| `.amber/progress.json` | run engine and skill progress (every phase) | no | `sdd-amber/progress` |
| `.amber/.state/last-run/<skill>.json` | each skill at its end (`last-run`) | no | `sdd-amber/last-run` |
| `.amber/rebuild-state.json` | rebuild engine | no (it is the run's working state) | `sdd-amber/rebuild-state` |
| `.amber/.state/implement-state.json` | implement engine | no | `sdd-amber/implement-state` |
| `.amber/.state/log.jsonl` | every command that changes the blueprint | no | `log-entry` (one line each) |

All files: UTF-8, two-space indentation, camelCase keys, ISO 8601 times with offset, paths with forward slashes, `null` for "not known". Within a `schemaVersion` fields are only added, never removed or renamed (see [schemas.md](schemas.md)). **Freshness** differs per file and is stated below; when you need certainty, call the CLI instead (it prints the same document computed now).

## `.amber/status.json`

**Purpose:** the project overview: counts, states and links to the detail documents. **Writer:** every CLI command that changes the blueprint, every skill at its end, the `SessionStart` and `Stop` hooks, and `sdd-amber status --write`. **Committed:** no (listed in `.amber/.gitignore`). **Freshness:** as old as the last write; `generatedAt` tells. A file edited by hand outside Claude is not noticed until the next write. `sdd-amber status --json` computes the same document now. **Schema:** `sdd-amber/status`.

Real output for the example project (the root path shortened):

```json
{
  "schema": "sdd-amber/status",
  "schemaVersion": 1,
  "pluginVersion": "0.1.0",
  "generatedAt": "2026-12-21T20:23:42+01:00",
  "blueprint": {
    "root": "/home/me/work/club-manager",
    "formatVersion": 1,
    "projectVersion": "1.2.0",
    "valid": true,
    "trusted": true
  },
  "nextAction": {
    "who": "user",
    "what": "answer-questions",
    "command": "/sdd-amber:resolve",
    "ref": "file:.amber/inbox/questions.md",
    "hint": "Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve."
  },
  "inbox": {
    "state": "needs-user",
    "questionsUnanswered": 2,
    "details": "file:.amber/inbox/status.json"
  },
  "rules": {
    "planned": 4,
    "implemented": 38,
    "shortcut": 1,
    "removed": 2,
    "withoutTest": 3,
    "withoutRationale": 0
  },
  "features": {
    "done": 0,
    "partial": 1,
    "planned": 0,
    "dropped": 0,
    "details": "file:.amber/audit/index.json"
  },
  "runs": [],
  "lastRuns": {}
}
```

- `nextAction.what` is one of `none`, `answer-questions`, `run-resolve`, `run-implement`, `resume-run`, `run-rebuild`, `fix-blocked`, `run-migrate`, `update-plugin`, `trust-commands`, `fix-validation`; `command` is a skill (`/sdd-amber:…`) or, for `trust-commands` and `fix-validation`, a CLI command; `ref` points to the file to look at (or `null`).
- `runs[]` has one entry per run (`kind` `implement` or `rebuild`, `state`, `step`, `area`, `progress` `{done,total}`, `reason`, `details` → `progress.json`).
- `lastRuns` maps a skill name to `{at, result, details}` once the skill has run.

## `.amber/inbox/status.json`

**Purpose:** the inbox and its questions, so a bot or editor can show them and answer them. `questions.md` stays the source of truth; this is a view. **Writer:** every CLI command that changes the inbox (`inbox answer`, `number`, `archive`, `presets install`, `migrate` …), `sdd-amber inbox status --write`, the `SessionStart` hook, and the `PostToolUse` hook after Claude edits something under `.amber/inbox/`. **Committed:** no. **Freshness:** a note a person drops into the folder is not seen until the next write; `sdd-amber inbox status --json` computes it now and refreshes the file. **Schema:** `sdd-amber/inbox-status`.

`state` is, in this order: `needs-user` (a question is unanswered or invalid), `needs-resolve` (nothing waits for a person, but answers, items or a pending `requests.md` exist), `empty`, `idle` (only skipped questions left). Real output, trimmed to the first of three questions (`Q2` is a multi-select question, `Q3` a free-text question):

```json
{
  "schema": "sdd-amber/inbox-status",
  "schemaVersion": 1,
  "generatedAt": "2026-12-21T20:23:43+01:00",
  "blueprintRoot": "/home/me/work/club-manager",
  "state": "needs-user",
  "counts": {
    "questionsUnanswered": 2,
    "questionsAnswered": 1,
    "questionsInvalid": 0,
    "questionsSkipped": 0,
    "itemsUnprocessed": 1,
    "requestsPending": false
  },
  "nextAction": {
    "who": "user",
    "what": "answer-questions",
    "command": "/sdd-amber:resolve",
    "hint": "Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve."
  },
  "questions": [
    {
      "id": "Q1",
      "area": "events",
      "title": "Should a member be told when they move up from the waiting list?",
      "select": "one",
      "options": [
        { "key": "a", "label": "no notice, the board tells the member by hand" },
        { "key": "b", "label": "a line is printed by the cancel command" },
        { "key": "c", "label": "a mail is sent" }
      ],
      "suggested": ["b"],
      "answer": null,
      "answerState": "unanswered",
      "context": "events-5 moves the first waiting member up when a participant cancels (D00008). The decision does not say whether the member is informed.",
      "evidence": [
        { "path": ".amber/behavior/events/decisions/D00008-waiting-list-moves-up-automatically.md" }
      ],
      "source": { "path": ".amber/inbox/questions.md", "line": 8, "anchor": "Q1" },
      "answerCommand": ["sdd-amber", "inbox", "answer", "Q1", "--select", "<keys>"]
    }
  ],
  "items": [
    {
      "path": ".amber/inbox/request-2026-12-21-1.md",
      "source": "human",
      "kind": "note",
      "areas": ["fees"],
      "date": "2026-12-21",
      "processed": false
    }
  ]
}
```

- `select` is `one`, `many` or `text`; for `text` questions `options` is empty and `answerCommand` ends in `--text <text>`.
- `answer` is `null` when unanswered, else `{"keys": [...]}`, `{"text": "..."}`, `{"other": "..."}`, `"skip"` or `"drop"`; `answerState` is `unanswered`, `answered`, `invalid`, `skipped` or `dropped`.
- `answerCommand` is an argument list (never a shell string): replace the placeholder and run it.
- `items[].source` is the name of the writer: `human`, `extract`, `resolve`, `external` (the default of `inbox add`) or the name you gave with `--source`.

## `.amber/audit/index.json`

**Purpose:** what was asked for and whether it is done (`features`), why the architecture is as it is (`architecture`), and where the rules came from. **Writer:** `sdd-amber index` and every command that creates an event. **Committed:** **yes** — it contains no timestamps, so it only changes when its content changes and can be compared in reviews. **Freshness:** regenerated whenever an event or a rule status changes; `sdd-amber audit status --json` prints the same content computed now (`--open` only features not done, `--feature E00002` one feature). **Schema:** `sdd-amber/audit-index`.

Real output for the example (the feature's rule list cut to its first rule; the example has no architecture decision yet):

```json
{
  "schema": "sdd-amber/audit-index",
  "schemaVersion": 1,
  "blueprintRoot": ".",
  "features": [
    {
      "event": "E00002",
      "title": "Family discount",
      "date": "2026-12-21",
      "source": "prompt",
      "path": ".amber/audit/E00002-feature-family-discount.md",
      "summary": "A discount for large families on the yearly fee, where children count towards the family size.",
      "businessReason": {
        "text": "The club wants to keep large families as members; several families left because the total fee was too high.",
        "basis": "stated"
      },
      "sources": [],
      "status": "partial",
      "changes": [],
      "requirements": [
        {
          "id": "E00002.R1",
          "text": "A family of at least three members receives a 20% reduction of its total yearly fee.",
          "reason": null,
          "from": null,
          "rules": ["fees-7"],
          "status": "planned",
          "anchor": "E00002.R1"
        },
        {
          "id": "E00002.R2",
          "text": "Children are members of the family for this reduction.",
          "reason": "Families with children are the group that left because of cost.",
          "from": null,
          "rules": ["members-4"],
          "status": "done",
          "anchor": "E00002.R2"
        }
      ],
      "rules": [
        {
          "id": "fees-7",
          "status": "planned",
          "since": "—",
          "verify": "test",
          "spec": ".amber/behavior/fees/spec.md",
          "anchor": "fees-7",
          "requirements": ["E00002.R1"],
          "rationale": "The club wants to keep large families as members; families had left because the total cost was too high."
        }
      ],
      "counts": { "implemented": 1, "shortcut": 0, "planned": 2, "removed": 0, "reviewOnly": 0 },
      "decisions": ["D00006"],
      "releasedIn": null
    }
  ],
  "architecture": [],
  "baselines": [
    { "event": "E00001", "rules": 38, "path": ".amber/audit/E00001-baseline-from-extract.md" }
  ],
  "rebuilds": [],
  "rulesWithoutOrigin": ["events-5"],
  "summary": { "features": 1, "done": 0, "partial": 1, "planned": 0, "dropped": 0, "architectureDecisions": 0 }
}
```

- Feature `status`: `done` (all requirements done), `partial`, `planned`, `dropped`. A requirement is `done` when all its rules are implemented (or shortcut).
- `sources` lists the inbox notes a feature came from (`path`, after `resolve` the archived copy `.amber/inbox/archive/<date>/…`); this is how a ticket system finds "its" feature (see [recipes.md](recipes.md), recipe 2). `from` says which source and which lines a requirement comes from (`null` for a prompt).
- `architecture[]` entries carry `comparison`, `decision`, `winner`, `variants[]` (`score`, `excluded`) and `passesAgreed`.
- `rulesWithoutOrigin` lists rules no event mentions; `validate` reports them as warnings.

## `.amber/progress.json`

**Purpose:** where an `implement` run, a rebuild **or any other skill** stands: phase, steps, durations, percentage and an estimate. One structure for every phase. Skills without a run (`init`, `resolve`, `extract`, `review`, `release`, `presets`, `migrate`, `architect`, `rebuild-export`, `rebuild-import`) write it with `run.kind` set to the skill name, every step in the phase `skill` with a `label` (for example `take-requests`, `apply`, `ask`); `preflight` begins it, `sdd-amber phase step <id>` moves it, `last-run` ends it. While an implement or rebuild run is open, the run owns the file. An implement run adds `counts.review` (`round`, `maxRounds`, `open`, `fixed`, `unresolved`) for its review loop. **Writer:** only the CLI (the run engine and the skill progress), atomically, at every state change (`start`/`next`, `advance`, `pause`, `resume`, `abort`, and the `Stop` hook when it pauses a run). **Committed:** no. **Freshness:** `run.updatedAt`; between two writes nothing changes. Before the first run the file does not exist; after a run ends it keeps the final state until the next run starts. **Schema:** `sdd-amber/progress`.

A rebuild that was just started (real output; `steps`, `rules` and the later phases are cut, marked `…`):

```text
{
  "schema": "sdd-amber/progress",
  "schemaVersion": 1,
  "run": { "id": "rebuild-2026-12-21T20-24-39", "kind": "rebuild", "scope": [ { "ref": "area:data" }, … ],
           "state": "running", "reason": null, "startedAt": "2026-12-21T20:24:39+01:00",
           "updatedAt": "2026-12-21T20:24:39+01:00", "endedAt": null, "elapsedSeconds": 0 },
  "current": { "phase": "setup", "area": null, "step": 1, "attempt": 1, "agent": null, "model": null,
               "startedAt": "2026-12-21T20:24:39+01:00" },
  "percent": { "steps": 0, "rules": 0 },
  "counts": { "steps": { "done": 0, "total": 25 }, "rules": { "done": 0, "total": 41, "blocked": 0 },
              "areas": { "done": 0, "total": 6, "blocked": 0 }, "attemptsFailed": 0, "assumptions": 0 },
  "phases": [ { "id": "setup", "state": "running", "startedAt": "2026-12-21T20:24:39+01:00", "endedAt": null, "durationSeconds": null },
              { "id": "arch-variants", "state": "pending", … }, … ],
  "steps": [ { "n": 1, "phase": "setup", "area": null, "state": "running", "attempts": 1, "startedAt": "2026-12-21T20:24:39+01:00", "endedAt": null, "durationSeconds": null }, … ],
  "rules": [ { "ref": "rule:data-1", "area": "area:data", "state": "planned" }, … ],
  "estimate": null
}
```

The fixed phase IDs are `setup`, `arch-variants`, `arch-judge`, `architecture`, `pause`, `skeleton`, `red`, `green`, `promote`, `refactor`, `verify`, `review`, `docs`, `done`; a phase a run does not use is listed with `state: "skipped"`. States of run, phase, area and step: `pending`, `running`, `done`, `failed` (an attempt failed, a retry follows), `blocked`, `skipped`; the run itself is `running`, `paused`, `blocked`, `done` or `aborted`, and `run.reason` explains the last three. Rule states: `planned`, `red`, `done`, `blocked`. A complete mid-run file (an `implement` run at 55%) is [examples/fixtures/progress-running.json](examples/fixtures/progress-running.json).

- `percent.steps` = finished steps ÷ all steps, `percent.rules` = rules `done` ÷ rules in scope, both integers 0–100.
- `steps` is complete from the start, so `counts.steps.total` stays fixed (a repair attempt in a rebuild's `verify` phase adds a step marked `"repair": true`). Over 2,000 rules `rules` is left out (`"rulesOmitted": true`); `sdd-amber implement status --json --rules` prints the complete list.
- **Durations** run from `next` to `advance` of a step in whole seconds; waiting while `paused` is not counted in step durations, but is part of `elapsedSeconds`.
- **`estimate`** is remaining steps × the median duration of finished steps of the same phase (this run first, earlier runs from `.amber/.state/progress-history.jsonl` second); `null` without any basis. `confidence` is `low` (under 3 finished steps), `medium` (3–9) or `high` (10 or more). It is an estimate, never a promise.
- **Stalled:** a run is stalled when `run.state` is `running` but `updatedAt` is older than the longest step duration of the run plus 15 minutes. The file itself never says so; `sdd-amber implement status --json` / `rebuild status --json` add `"stalled": true`, and [examples/progress-monitor.sh](examples/progress-monitor.sh) computes it from the file.

## `.amber/.state/last-run/<skill>.json`

**Purpose:** the result of the latest run of a skill (`resolve`, `implement`, `extract`, …) — the only reliable way to read what a headless skill did. **Writer:** each skill at its end through `sdd-amber last-run` (the file is validated before it is written; `nextAction` is taken from the project status). **Committed:** no. **Freshness:** the file of a skill that never ran does not exist; compare `endedAt` with the time you started the run. **Schema:** `sdd-amber/last-run`. Real output of `sdd-amber last-run --skill resolve --result ok --summary "Created E00003" --changed event:E00003`:

```json
{
  "schema": "sdd-amber/last-run",
  "schemaVersion": 1,
  "skill": "resolve",
  "startedAt": "2026-12-21T20:24:11+01:00",
  "endedAt": "2026-12-21T20:24:11+01:00",
  "result": "ok",
  "summary": "Created E00003",
  "changed": ["event:E00003"],
  "questionsAsked": [],
  "nextAction": {
    "who": "user",
    "what": "run-resolve",
    "command": "/sdd-amber:resolve",
    "ref": "file:.amber/inbox/status.json",
    "hint": "The inbox has items to process: run /sdd-amber:resolve."
  }
}
```

`result` is `ok`, `partial`, `blocked` or `stopped`. `questionsAsked` holds `question:` references. The same file may exist for each of `init`, `presets`, `extract`, `resolve`, `status`, `review`, `release`, `migrate`, `rebuild-export`, `rebuild-import`, `rebuild`, `implement` and `architect`.

## Run state files

`.amber/rebuild-state.json` (a rebuild) and `.amber/.state/implement-state.json` (an `implement` run) are the files the run engine works from; `progress.json` is a view of them. A reader normally uses `progress.json`. Both state files have the keys `schema`, `schemaVersion`, `kind`, `state` (`running`, `paused`, `blocked`, `done`, `aborted`), `reason`, `step`, `area`, `attempt`, `startedAt`, `updatedAt`, `scope`, `progress` and `blocked`, `assumptions`, plus engine-internal keys (`runId`, `steps`, `rules`, …) that may change within a version. **Committed:** no. **Schemas:** `sdd-amber/rebuild-state`, `sdd-amber/implement-state`. Real head of a rebuild's state after `rebuild next` and `rebuild pause`:

```text
{
  "schema": "sdd-amber/rebuild-state",
  "schemaVersion": 1,
  "kind": "rebuild",
  "state": "paused",
  "reason": "paused by the user",
  "step": "0 setup",
  "area": null,
  "attempt": 1,
  "startedAt": "2026-12-21T20:24:39+01:00",
  "updatedAt": "2026-12-21T20:24:43+01:00",
  "scope": [ { "ref": "area:data" }, { "ref": "area:members" }, … ],
  "progress": { "done": 0, "total": 41, "areas": { "data": { "done": 0, "total": 5 }, … } },
  "blocked": [],
  "assumptions": [],
  …
}
```

Do not write these files; use `implement pause|resume|abort` and `rebuild pause|resume` ([cli.md](cli.md)).

## `.amber/.state/log.jsonl`

**Purpose:** the change log for integrations: a system that wants to react to changes reads the new lines. It is local runtime data, not an audit (the audit trail of `.amber/audit/` is the record of what was decided). **Writer:** every CLI command that changes the blueprint appends one line. **Committed:** no. **Freshness:** append-only; rotated at 5 MB, the old part gets a numeric suffix (remember a byte offset and start again from 0 when the file became smaller). **Schema:** `log-entry` (one JSON object per line, no `schema` key). Real lines:

```json
{"at": "2026-12-21T20:23:34+01:00", "command": "trust", "skill": null, "changed": ["file:.amber/.state/trust.json"], "result": "ok"}
{"at": "2026-12-21T20:23:59+01:00", "command": "inbox add", "skill": null, "changed": ["file:.amber/inbox/ticketsystem-2026-12-21-1.md"], "result": "ok"}
{"at": "2026-12-21T20:24:08+01:00", "command": "inbox answer", "skill": null, "changed": ["file:.amber/inbox/questions.md"], "result": "ok"}
```

`skill` is the name of the calling skill when the command ran inside one (`--skill <name>`), else `null`. `changed` holds references ([references.md](references.md)). [examples/dashboard-mirror.sh](examples/dashboard-mirror.sh) shows a reader that remembers its position.
