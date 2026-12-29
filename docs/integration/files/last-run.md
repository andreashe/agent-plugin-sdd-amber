# `.amber/.state/last-run/<skill>.json`: did my job succeed?

Use this file after you started a skill without a person, for example in CI or a bot. The text that Claude prints
is not an interface. This file is. Not committed. Schema: `sdd-amber/last-run`.

Each skill writes it at its end. There is one file for each of `init`, `presets`, `extract`, `resolve`, `status`,
`review`, `release`, `migrate`, `rebuild-export`, `rebuild-import`, `rebuild`, `implement` and `architect`.
A skill that never ran has no file.

Run the commands in the project root (the folder with `.amber/`). The outputs are real. They come from a copy of `examples/club-manager`. The commands need `jq`.

## Did it work?

```sh
jq -r '"\(.result): \(.summary)"' .amber/.state/last-run/resolve.json
```

```text
ok: Created E00003
```

| `result` | Meaning | A job should |
|---|---|---|
| `ok` | finished | go on |
| `partial` | a part is done | go on and report it |
| `blocked` | it cannot go on | tell a person |
| `stopped` | ended early | tell a person |

## Is this the result of my run?

An old file stays until the next run. Compare `endedAt` with the time you started your job.

```sh
jq -r --arg since "2020-01-01" 'if .endedAt > $since then "fresh" else "old: ignore" end' .amber/.state/last-run/resolve.json
```

```text
fresh
```

## What did it change, and what is next?

```sh
jq -r '"changed: \(.changed | join(", "))\nnext: \(.nextAction.command // "nothing")"' .amber/.state/last-run/resolve.json
```

```text
changed: event:E00003
next: /sdd-amber:resolve
```

## All fields

| Field | Example | Meaning |
|---|---|---|
| `skill` | `resolve` | which skill |
| `startedAt`, `endedAt` | `2026-12-21T20:24:11+01:00` | when |
| `result` | `ok` | see above |
| `summary` | `Created E00003` | one line for a person |
| `changed` | `["event:E00003"]` | references ([references.md](../references.md)) |
| `questionsAsked` | `[]` | `question:` references; answer them via [inbox-status.md](inbox-status.md) |
| `nextAction` | | same as in [status.md](status.md) |

## Example file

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
