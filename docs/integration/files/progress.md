# `.amber/progress.json`: how far is the run?

Use this file to watch an `implement` run, a rebuild or another long skill: how far it is, what it does now,
when it may finish, and whether it needs you.

- Only need to know **whether** a run exists? Read `runs` in [status.md](status.md).
- Run is over and you want the result? Read [last-run.md](last-run.md).

The file is written by the CLI at every state change. It is not committed. It does not exist before the first run,
and keeps the last state after a run. Schema: `sdd-amber/progress`.

Run the commands in the project root (the folder with `.amber/`). The outputs are real. They come from a copy of `examples/club-manager`. The commands need `jq`. Here the file is
[progress-running.json](../../../examples/integration/fixtures/progress-running.json): an `implement` run in the middle of its work.
Some use cases use the paused or blocked file from the same folder; the text says so.

## How far is the run?

For a progress bar or a chat message:

```sh
jq -r '"\(.percent.steps)% (\(.counts.steps.done) of \(.counts.steps.total) steps), \(.counts.rules.done) of \(.counts.rules.total) rules done"' .amber/progress.json
```

```text
55% (5 of 9 steps), 1 of 3 rules done
```

There are two percentages:

| Field | Counts | Use it for |
|---|---|---|
| `percent.steps` | finished steps of all steps | the progress bar: it grows with every step |
| `percent.rules` | rules that are done of all rules in scope | "how much of my wish is built": it jumps only when a rule is finished |

## What is it doing right now?

```sh
jq -r '"\(.current.phase) in \(.current.area.ref), attempt \(.current.attempt), by \(.current.agent) (\(.current.model))"' .amber/progress.json
```

```text
green in area:fees, attempt 2, by amber-implementer (sonnet)
```

`green` means: the tests exist and the code is being written. `attempt 2` means: the first try did not pass.
The phases are explained under [Phases](#phases).

## When will it finish?

```sh
jq -r 'if .estimate then "about \(.estimate.remainingSeconds / 60 | floor) minutes left, finish \(.estimate.finishAt), confidence \(.estimate.confidence)" else "no estimate yet" end' .amber/progress.json
```

```text
about 19 minutes left, finish 2026-12-21T10:00:22+01:00, confidence low
```

Always show `confidence` with the time. `estimate` is `null` at the start of a first run: nothing is finished yet
to measure.

## Is it stuck?

The file never says "stalled" itself. A run is stalled when it says `running`, but it was not updated for longer
than its longest step plus 15 minutes. `NOW` is fixed here to show the result; use the current time.

```python
import json
from datetime import datetime

with open(".amber/progress.json", encoding="utf-8") as handle:
    doc = json.load(handle)
NOW = datetime.fromisoformat("2026-12-21T11:30:00+01:00")
limit = max(step["durationSeconds"] or 0 for step in doc["steps"]) + 900
age = int((NOW - datetime.fromisoformat(doc["run"]["updatedAt"])).total_seconds())
stalled = doc["run"]["state"] == "running" and age > limit
print("stalled" if stalled else "alive", "- last update", age, "s ago, limit", limit, "s")
```

```text
stalled - last update 6528 s ago, limit 1388 s
```

[progress-monitor.py](../../../examples/integration/progress-monitor.py) does this and raises alarms.

## Does it need me?

With the paused file:

<!-- fixture: progress-paused -->
```sh
jq -r '"\(.run.state): \(.run.reason)"' .amber/progress.json
```

```text
paused: stopped without progress
```

| `run.state` | Meaning | What to do |
|---|---|---|
| `running` | the run works | wait |
| `paused` | stopped, can go on | start the skill again (`/sdd-amber:implement` or `/sdd-amber:rebuild`) without arguments |
| `blocked` | it cannot go on | read the reason, fix it, then resume |
| `done` | finished | read [last-run.md](last-run.md) |
| `aborted` | ended by the user | nothing |

## What failed?

With the blocked file:

<!-- fixture: progress-blocked -->
```sh
jq -r '.steps[] | select(.state == "blocked" or .state == "failed") | "step \(.n), \(.phase) \(.area.ref): \(.lastFailure)"' .amber/progress.json
```

```text
step 5, green area:fees: 2 tagged tests still fail: rule:fees-7, rule:fees-8
```

The rules of a blocked area stay `planned`. An inbox note explains why.

## Which rules are not built yet?

```sh
jq -r '.rules[] | select(.state != "done") | "\(.ref) \(.state)"' .amber/progress.json
```

```text
rule:fees-7 red
rule:fees-8 red
```

| `rules[].state` | Meaning |
|---|---|
| `planned` | no work yet |
| `red` | the test is written and fails, the code is missing |
| `done` | built, the test passes |
| `blocked` | could not be built |

## Where did the time go?

```sh
jq -r '.steps[] | select(.state == "done") | "step \(.n) \(.phase) \(.area.ref // "-"): \(.durationSeconds)s"' .amber/progress.json
```

```text
step 1 setup -: 4s
step 2 red area:members: 310s
step 3 red area:fees: 402s
step 4 green area:members: 488s
step 6 promote area:members: 21s
```

Waiting while `paused` is not counted in a step. It is part of `run.elapsedSeconds`.

## All fields

| Field | Example | Meaning |
|---|---|---|
| `run.id` | `implement-2026-12-21T09-20-00` | tells one run from the next |
| `run.kind` | `implement` | `implement`, `rebuild` or the name of another skill |
| `run.scope` | `event:E00002` | what was asked to be built |
| `run.state` | `running` | see [Does it need me?](#does-it-need-me) |
| `run.reason` | `null` | why it is paused, blocked or aborted |
| `run.startedAt`, `updatedAt`, `endedAt` | `2026-12-21T09:41:12+01:00` | `endedAt` is `null` while the run is open |
| `run.elapsedSeconds` | `1272` | time since the start, pauses included |
| `current.phase`, `area`, `step` | `green`, `area:fees`, `5` | the step that is worked on |
| `current.attempt` | `2` | tries of this step |
| `current.agent`, `model` | `amber-implementer`, `sonnet` | who does it; `null` if no agent |
| `percent.steps`, `percent.rules` | `55`, `33` | whole numbers from 0 to 100 |
| `counts.steps`, `rules`, `areas` | `{"done": 5, "total": 9}` | `rules` and `areas` also count `blocked` |
| `counts.attemptsFailed` | `1` | failed tries so far; a rising number shows trouble |
| `counts.assumptions` | `0` | points the agents had to assume; check them in the inbox |
| `counts.review` | `{"round": 1, ...}` | only `implement`: `round`, `maxRounds`, `open`, `fixed`, `unresolved` findings |
| `phases[]`, `steps[]` | one entry each | with `state`, start, end, duration |
| `rules[]` | `{"ref": "rule:fees-7", "state": "red"}` | left out over 2,000 rules (`rulesOmitted: true`); then use `sdd-amber implement status --json --rules` |
| `estimate` | `{"remainingSeconds": 1150, ...}` | remaining steps times the median duration of finished steps of the same phase. `confidence`: `low` under 3 finished steps, `medium` 3 to 9, `high` from 10. Never a promise |

Skills without a run (`init`, `resolve`, `extract`, `review`, `release`, `presets`, `migrate`, `architect`,
`rebuild-export`, `rebuild-import`) set `run.kind` to their name. Their steps are in the phase `skill` and have a
`label`. While an `implement` or rebuild run is open, the run owns the file.

## Phases

`setup`, `arch-variants` (draft architectures), `arch-judge` (score them), `architecture` (record the choice),
`pause`, `skeleton` (empty project frame), `red` (write failing tests), `green` (write code), `promote` (mark rules
built), `refactor`, `verify`, `review`, `docs`, `done`. A phase that a run does not use has `state: "skipped"`.

## A real file

A rebuild that was just started. Long lists are cut and marked `…`.

```text
55% (5 of 9 steps), 1 of 3 rules done
```
