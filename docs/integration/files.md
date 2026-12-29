# The JSON files

Reading a file costs nothing and needs no Python. The plugin keeps a handful of JSON files up to date. This page says which file answers which question. The [pages in files/](files/index.md) explain each file, with examples how to read it. Paths are relative to the project root (the folder with `.amber/`).

## Which file for which question

| Question | File | Field |
|---|---|---|
| Must a human answer or do something? What is the next step? | `.amber/status.json` | `nextAction` |
| Is the blueprint valid and current? | `.amber/status.json` | `blueprint` |
| How many rules are planned / implemented / without test? | `.amber/status.json` | `rules` |
| Is a run going? Paused? | `.amber/status.json` | `runs` |
| Which questions are open, and with which options? | `.amber/inbox/status.json` | `questions` |
| Is anything in the inbox waiting for `resolve`? | `.amber/inbox/status.json` | `state`, `items` |
| Is feature E00002 done? Which requirement is missing? | `.amber/audit/index.json` | `features` |
| Which requirements of the next release are not proven yet? | `.amber/status.json` | `coverage` |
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
| `.amber/inbox/request.json` (when switched on) | CLI, hooks, **and other systems** (answers, requests) | no | `sdd-amber/request` |
| `.amber/audit/index.json` | `index` and every command that creates an event | **yes** | `sdd-amber/audit-index` |
| `.amber/audit/evidence.json` | review, `rules promote --evidence`, accepted gaps | **yes** | `sdd-amber/evidence` |
| `.amber/progress.json` | run engine and skill progress (every phase) | no | `sdd-amber/progress` |
| `.amber/.state/last-run/<skill>.json` | each skill at its end (`last-run`) | no | `sdd-amber/last-run` |
| `.amber/rebuild-state.json` | rebuild engine | no (it is the run's working state) | `sdd-amber/rebuild-state` |
| `.amber/.state/implement-state.json` | implement engine | no | `sdd-amber/implement-state` |
| `.amber/.state/log.jsonl` | every command that changes the blueprint | no | `log-entry` (one line each) |

All files: UTF-8, two-space indentation, camelCase keys, ISO 8601 times with offset, paths with forward slashes, `null` for "not known". Within a `schemaVersion` fields are only added, never removed or renamed (see [schemas.md](schemas.md)). **Freshness** differs per file and is stated below; when you need certainty, call the CLI instead (it prints the same document computed now).

Instead of reading the files you can have them sent to you on every change: [notifications.md](agentcore/notifications.md).

## Pages per file

| File | Page |
|---|---|
| `.amber/status.json` | [status.md](files/status.md) |
| `.amber/inbox/status.json` | [inbox-status.md](files/inbox-status.md) |
| `.amber/inbox/request.json` | [request.md](files/request.md) |
| `.amber/audit/index.json` | [audit-index.md](files/audit-index.md): also which requirements are implemented or covered |
| `.amber/progress.json` | [progress.md](files/progress.md) |
| `.amber/.state/last-run/<skill>.json` | [last-run.md](files/last-run.md) |
| run state files | [run-state.md](files/run-state.md) |
| `.amber/.state/log.jsonl` | [change-log.md](files/change-log.md) |
