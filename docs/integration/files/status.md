# `.amber/status.json`: what is going on in this project?

Read this file first. A dashboard or bot needs only this file to decide whether to act. The other files give the
details. It is not committed. Schema: `sdd-amber/status`.

It is written by every command that changes the blueprint, by skills and hooks, and by `sdd-amber status --write`.
It is as old as `generatedAt`. `sdd-amber status --json` computes it now.

Run the commands in the project root (the folder with `.amber/`). The outputs are real. They come from a copy of `examples/club-manager`. The commands need `jq`.

## Must somebody do something?

```sh
jq -r '.nextAction | "\(.who): \(.what) -> \(.command)\n\(.hint)"' .amber/status.json
```

```text
user: answer-questions -> /sdd-amber:resolve
Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve.
```

`who: none` means nothing is to do. Otherwise show `hint` to the person. There is only one next action; the most
urgent one wins.

| `nextAction.what` | Situation | Command |
|---|---|---|
| `update-plugin` | the blueprint is newer than the plugin | update the plugin |
| `run-migrate` | the blueprint format is old | `/sdd-amber:migrate` |
| `fix-validation` | the blueprint has errors | `sdd-amber validate` |
| `answer-questions` | the plugin has questions | `/sdd-amber:resolve` |
| `fix-blocked` | a run cannot go on | the skill of the run |
| `resume-run` | a run is paused or still running: check `runs[].state` | the skill of the run |
| `run-resolve` | the inbox has items | `/sdd-amber:resolve` |
| `run-rebuild` | a rebuild is prepared | `/sdd-amber:rebuild` |
| `run-implement` | wishes are not built yet | `/sdd-amber:implement` |
| `none` | nothing to do | |

## Can I trust the numbers? (CI health check)

```sh
jq -r '.blueprint | "valid=\(.valid) trusted=\(.trusted)"' .amber/status.json
```

```text
valid=true trusted=true
```

`valid=false`: fix the blueprint first. `trusted` is always `true`; the field stays only for older callers.

## How much is built, and how much is untested?

```sh
jq -r '.rules | "implemented \(.implemented), shortcut \(.shortcut), planned \(.planned), without test \(.withoutTest)"' .amber/status.json
```

```text
implemented 38, shortcut 1, planned 4, without test 3
```

`planned` means not yet verified. `withoutTest` counts rules that need a test and have none (removed and review
rules are not counted). It is the test debt.

## Can we release?

```sh
jq -r '.coverage | "not proven: \(.open) \(.openRequirements)"' .amber/status.json
```

```text
not proven: 2 ["E00002.R1","E00002.R3"]
```

`coverage` counts the requirements of the features that bring something new into the next release. Here the
release would stop, because two are missing; with `0` open ones it goes on. The tests are not run for this; `sdd-amber audit coverage --run-tests` does that.
Features that are not finished at all are counted under `features`.

To see which ones, use [audit-index.md](audit-index.md).

## Is a run going on?

```sh
jq -r 'if .runs == [] then "no run" else .runs[] | "\(.kind) \(.state) \(.progress.done)/\(.progress.total)" end' .amber/status.json
```

```text
no run
```

Details are in [progress.md](progress.md).

## All fields

| Field | Example | Meaning |
|---|---|---|
| `generatedAt` | `2026-12-21T20:23:42+01:00` | age of the numbers |
| `pluginVersion` | `0.2.0` | plugin that wrote the file |
| `blueprint.projectVersion` | `1.2.0` | version of your project |
| `blueprint.formatVersion` | `1` | version of the blueprint format |
| `nextAction.ref` | `file:.amber/inbox/questions.md` | file to open, or `null` |
| `inbox.state`, `questionsUnanswered` | `needs-user`, `2` | see [inbox-status.md](inbox-status.md) |
| `rules.withoutRationale` | `0` | rules with no business reason written |
| `features` | `done`, `partial`, `planned`, `dropped` | number of wishes by status |
| `coverage` | `proven`, `open`, `accepted`, `dropped`, `openRequirements` | requirements of the next release: proven, missing something, accepted by a person, no longer wanted; the IDs of the open ones |
| `runs[]` | `kind`, `state`, `step`, `area`, `progress`, `reason`, `review` | one entry per run |
| `lastRuns.<skill>` | `at`, `result`, `details` | see [last-run.md](last-run.md) |

## Example file

```json
{
  "schema": "sdd-amber/status",
  "schemaVersion": 1,
  "pluginVersion": "0.2.0",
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
  "coverage": {
    "proven": 1,
    "open": 2,
    "accepted": 0,
    "dropped": 0,
    "openRequirements": ["E00002.R1", "E00002.R3"]
  },
  "runs": [],
  "lastRuns": {}
}
```
