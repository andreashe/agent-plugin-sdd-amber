# Recipes

Seven complete scenarios. Each one names its scripts in [examples/](../../examples/integration/) — a POSIX shell version (needs `jq`) and a Python version (standard library only) with identical behavior — and shows the commands and the JSON or text seen at every step. Everything was produced with the scripts against a fresh copy of `examples/club-manager`; the tests in `tests/test_integration_examples.py` run every script this way, so the output below cannot drift from the interface.

All scripts take the project directory as the first argument and read the command from the environment:

```sh
export SDD_AMBER=sdd-amber            # default; may hold several words, e.g. "python -m sdd_amber"
export CLAUDE=claude                  # only poll-next-action: the claude command
```

Before the first run in a project, a person looks at the project commands and runs `sdd-amber trust` once (see [troubleshooting.md](troubleshooting.md)).

| # | Recipe | Scripts |
|---|---|---|
| 1 | Keep a project moving | `poll-next-action.sh`, `poll-next-action.py` |
| 2 | Submit a wish and follow it to "done" | `submit-wish.sh`, `submit-wish.py`, `follow-feature.sh`, `follow-feature.py` |
| 3 | Show open questions to a person, write the answers back | `answer-questions.sh`, `answer-questions.py` |
| 4 | Mirror the blueprint in a dashboard | `dashboard-mirror.sh`, `dashboard-mirror.py` |
| 5 | CI gate | `ci-gate.sh`, `ci-gate.py` |
| 6 | Move a blueprint into a new project and prepare a rebuild | `rebuild-from-json.sh`, `rebuild-from-json.py`, `answers-rebuild-import.example.json`, `rebuild-config.json` |
| 7 | Monitor the progress of a run | `progress-monitor.sh`, `progress-monitor.py`, `fixtures/progress-*.json` |

## 1. A polling loop that keeps the project moving

**Idea:** read `nextAction`, act on it, repeat. Deterministic work is done by the loop; model work is started headless; anything that needs a person ends the loop with a clear message.

```sh
sdd-amber -C club status --json | jq '.nextAction'
```

```json
{
  "who": "user",
  "what": "answer-questions",
  "command": "/sdd-amber:resolve",
  "ref": "file:.amber/inbox/questions.md",
  "hint": "Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve."
}
```

The script `poll-next-action.sh club --max-iterations 3 --interval 0` (or `python poll-next-action.py club …`) prints one line per iteration:

```text
[1] nextAction=answer-questions: a human is needed: Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve.
```

and ends with exit code `10`. What it does for each `nextAction.what`:

| `what` | The loop |
|---|---|
| `none` | prints `nothing to do`, exit `0` |
| `answer-questions`, `fix-blocked`, `fix-validation`, `run-migrate`, `update-plugin`, `trust-commands` | a person is needed: prints the `hint`, exit `10` |
| `run-resolve` | starts `claude -p "/sdd-amber:resolve" …` headless, checks `is_error`, prints `summary` of the last-run file, repeats |
| `resume-run` | waits while `runs[0].state` is `running`; otherwise starts the skill named in `command` |
| `run-implement` | only with `--implement` (building code unattended is the operator's decision); otherwise exit `10` |

After the questions were answered (recipe 3), `--dry-run` shows what would be started without starting it:

```text
[1] nextAction=run-resolve: would run: claude -p /sdd-amber:resolve --output-format json --permission-mode dontAsk --allowedTools 'Bash(sdd-amber *),Edit,Write,Read,Glob,Grep,Agent'
```

Without `--dry-run` the loop runs that command in the project directory with `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, treats `is_error: true` or a non-zero exit as failure (exit `1`) and, after a successful run, prints for example `[1] resolve finished: ok - 2 questions applied, E00003 created.` Exit codes: `0` nothing left (or dry-run), `10` a person is needed, `3` `--max-iterations` reached, `1` a headless run failed, `2` cannot read the status. `--interval` (seconds, default 30) is the pause between iterations. Details of the headless command: [headless-skills.md](headless-skills.md).

## 2. A ticket system submits a wish and follows it to "done"

**Idea:** hand the wish over with `inbox add` (source = your system), let `resolve` turn it into a feature, and watch the feature in the audit index until all its requirements are done.

**Step 1 — submit.** `submit-wish.sh club "Members should get a birthday greeting on the club's mailing list." --areas members` runs `sdd-amber inbox add --text … --kind feature --source ticketsystem --areas members --json` and prints:

```text
submitted file:.amber/inbox/ticketsystem-2026-12-21-1.md
note ticketsystem-2026-12-21-1.md
```

The CLI output (`--json`) is:

```json
{
  "schema": "sdd-amber/command-result",
  "schemaVersion": 1,
  "command": "inbox add",
  "result": "ok",
  "changed": [".amber/inbox/ticketsystem-2026-12-21-1.md"],
  "note": {
    "ref": "file:.amber/inbox/ticketsystem-2026-12-21-1.md",
    "path": ".amber/inbox/ticketsystem-2026-12-21-1.md"
  }
}
```

Keep the note's file name. The inbox now has one more unprocessed item (`sdd-amber inbox status --json` → `counts.itemsUnprocessed`), and `nextAction` stays `answer-questions` while questions are open, then becomes `run-resolve`.

**Step 2 — let `resolve` run** (recipe 1, or by hand: `claude -p "/sdd-amber:resolve"`). It reads the note, decides open points itself, asks only for what nobody but a person can know (such questions appear in `inbox status`, recipe 3), and creates a feature event with rules, decisions and a reason. The archived note is then listed under the event's `sources`.

**Step 3 — follow.** `follow-feature.sh club --note ticketsystem-2026-12-21-1.md --max-polls 2 --interval 0` polls `sdd-amber audit status --json` and looks for the feature whose `sources` contain the note. Before `resolve` has run:

```text
poll 1/2: not processed yet: ticketsystem-2026-12-21-1.md
poll 2/2: not processed yet: ticketsystem-2026-12-21-1.md
```

(exit `3`). After `resolve`, the audit index holds the feature with the archived note as a source — this part of the document has this shape (it needs a model run to produce, so it is shown from the format specification):

```text
"sources": [ { "path": ".amber/inbox/archive/2026-12-21/ticketsystem-2026-12-21-1.md" } ],
"status": "planned",
"requirements": [ { "id": "E00003.R1", "text": "…", "from": { "source": 0, "lines": [1] }, "rules": ["members-8"], "status": "planned", … } ]
```

Once a feature exists the follower prints its requirements. With the feature `E00002` of the club project (`--event E00002`):

```text
poll 1/2: E00002 "Family discount" status=partial requirements: R1 planned, R2 done, R3 planned
poll 2/2: E00002 "Family discount" status=partial requirements: R1 planned, R2 done, R3 planned
```

The exit code is `3` while the feature is not done; the line ends in `status=done requirements: R1 done, R2 done, R3 done` with exit `0` after `implement` has built the rules (the test marks the two planned rules implemented in its copy to show this). A dropped feature ends with `4`. A ticket system maps `done` to "closed" and `partial` to "in progress". To see why a requirement is still open, resolve it with `sdd-amber get req:E00002.R1 --json`.

## 3. A bot shows open questions to a person and writes the answers back

**Idea:** `inbox status` lists the questions with their options; `inbox answer` writes the replies, including multi-select, in one call.

```sh
sdd-amber -C club inbox status --json >/dev/null; echo $?     # prints 10: a person must answer
./answer-questions.sh club
```

```text
Q1 [events] one: Should a member be told when they move up from the waiting list?
   a) no notice, the board tells the member by hand
   b) a line is printed by the cancel command (suggested)
   c) a mail is sent
Q3 [members] text: Which address parts should be stored separately?
```

(`Q2` is answered already; `--all` lists it too: `Q2 [fees] many: …` with its options and `answer: {"keys":["a"]}`.) Exit code `10` = a question waits for a person. The bot renders `select: one` as single choice, `many` as multi-select and `text` as a text box; the full question is in `inbox status` (`context`, `evidence`).

The replies go into an answers file in the format of `answers-resolve` ([examples/answers-resolve.example.json](../../examples/integration/answers-resolve.example.json)); `Q2` is the multi-select question:

```json
{
  "schema": "sdd-amber/answers-resolve",
  "schemaVersion": 1,
  "answers": [
    { "question": "Q1", "keys": ["b"] },
    { "question": "Q2", "keys": ["a", "b"] },
    { "question": "Q3", "text": "Street, number, postcode and city as separate fields" }
  ]
}
```

`answer-questions.sh club --answers answers.json` turns it into one call — `sdd-amber inbox answer Q1 --select b Q2 --select a,b Q3 --text "Street, number, postcode and city as separate fields" --json` — and prints:

```text
answered 3 question(s)
state=needs-resolve unanswered=0
```

`inbox status` now shows `Q2`'s `answer` as `{"keys":["a","b"]}`, `Q1` as `{"keys":["b"]}` and `Q3` as `{"text":"…"}`; `nextAction` is `run-resolve` (recipe 1 starts it). An answer the CLI cannot accept is refused with exit `1` and nothing is written for that call:

```text
refused: Q1: unknown option key z (options: a, b, c)
```

Other answer forms: `{"question": "Q4", "none": true}` (none of the options), `{"question": "Q5", "other": "…"}`, `{"question": "Q6", "skip": true}` (stay open, ignored by the state), `{"question": "Q7", "drop": true}`.

## 4. A dashboard mirrors the blueprint and refreshes on `log.jsonl`

**Idea:** load `export` once; afterwards watch `.amber/.state/log.jsonl` and reload only when a line was added.

```sh
./dashboard-mirror.sh club mirror          # first run: export, remember the end of log.jsonl
```

```text
exported rules=45 decisions=13 events=2 questions=3
```

This writes `mirror/export.json` (`sdd-amber export --json`: `areas`, `layers`, `rules`, `rationale`, `decisions`, `events`, `requirements`, `questions`, `comparisons`, `links`; see [references.md](references.md)) and `mirror/log.offset` (the byte position in `log.jsonl`). A second call without changes:

```text
poll 1: no change
```

After somebody added a wish (`sdd-amber inbox add …`), `log.jsonl` has a new line:

```json
{"at": "2026-12-21T20:25:10+01:00", "command": "inbox add", "skill": null, "changed": ["file:.amber/inbox/external-2026-12-21-1.md"], "result": "ok"}
```

and the next call prints what happened and re-exports:

```text
poll 1: 1 new log line(s)
change: inbox add file:.amber/inbox/external-2026-12-21-1.md
exported rules=45 decisions=13 events=2 questions=3
```

For a live dashboard run it with `--max-polls 1000 --interval 10`. The `changed` references tell the dashboard which entries to reload without comparing documents (`sdd-amber get <ref> --json`). When `log.jsonl` shrinks (rotation at 5 MB) the script starts again from the beginning. Keep `status.json` and `inbox/status.json` for the headline numbers; they are cheaper than `export`.

## 5. A CI job fails when the blueprint is invalid or features are not done

```sh
./ci-gate.sh club; echo "exit $?"
```

```text
validate: pass (0 errors, 1 warnings)
features: 1 not done
  E00002 "Family discount" (partial)
exit 4
```

Exit codes: `0` valid and every feature done, `1` validation errors (their codes and messages are printed, e.g. `error rule-decision-missing: fees-7 references decision D99999, which does not exist`), `4` features not done, `2` a command could not run. The script is two commands: `sdd-amber validate --json` (exit `1` on errors) and `sdd-amber audit status --json --open` (the features that are not done). Use only the first line in a pipeline that may run while features are in progress. In a GitLab or GitHub job it is one line: `sh examples/integration/ci-gate.sh .` (needs `jq`) or `python examples/integration/ci-gate.py .`. After `implement` has built the planned rules the same job ends with `features: all done` and exit `0`.

## 6. Move a blueprint into a new project and prepare a rebuild

**Idea:** a rebuild runs in a new project. The old one writes everything into one folder (`rebuild export`), the new one takes it in (`rebuild import`). Both are plain commands without a model, the same ones the skills `rebuild-export` and `rebuild-import` use. The old project gets only the folder `.amber/rebuild/export/`.

What should change is an optional answers file ([examples/answers-rebuild-import.example.json](../../examples/integration/answers-rebuild-import.example.json), schema `answers-rebuild-import`); without it everything stays as it was:

```json
{
  "schema": "sdd-amber/answers-rebuild-import",
  "schemaVersion": 1,
  "change": { "language": "Node.js with TypeScript", "framework": null },
  "models": { "architect": "opus", "implement": "sonnet" },
  "pauseAfterArchitect": false
}
```

```sh
./rebuild-from-json.sh club club-v2 answers-rebuild-import.example.json
```

```text
exported: .amber/rebuild/export
imported: 41 rules to build, free layers: tech
start: cd /tmp/work/club-v2 && claude -p "/sdd-amber:rebuild"
```

Step by step:

1. `sdd-amber -C club rebuild export --json` prints `folder`, `path` (absolute), `aspects` (what may change, with the current value), `openInbox`, `rulesWithoutTest`, `reviewRules` and `shortcuts`. With validation errors or an active run it exits `1`, `result` is `stop`, `stop` and `errors` say why, and nothing is written.
2. `sdd-amber -C club-v2 init-blueprint --json` creates the blueprint of the new project with the folder `.amber/rebuild/import/`.
3. The content of the export folder is copied into the import folder. `sdd-amber rebuild import --check --json` shows what was found without writing anything.
4. `sdd-amber -C club-v2 rebuild import --answers <file> --json` takes over the blueprint, sets every built rule back to `planned` (the former status is remembered) and writes `.amber/rebuild.md`. It prints `layers`, `toBuild` (number of rules), `reset`, `defaults`, `openInbox`, `backup` and `next`. An unknown aspect, a damaged export or a project that already has rules of its own exits `1` and changes nothing. Open inbox items of the old project come along and do not stop anything.

`sdd-amber -C club-v2 rebuild config --json` prints the resulting settings; [examples/rebuild-config.json](../../examples/integration/rebuild-config.json) shows the format (schema `rebuild-config`). To change them, edit `.amber/rebuild.md` before the start.

Afterwards `status --json` in the new project has the next action `run-rebuild` (or `run-resolve` when open inbox items came along).

**Start the rebuild** headless **in the new project**, with the permissions of [headless-skills.md](headless-skills.md) and the test runner of the new project allowed:

```sh
cd /tmp/work/club-v2
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 claude -p "/sdd-amber:rebuild" --output-format json \
  --permission-mode dontAsk --allowedTools "Bash(sdd-amber *),Bash(python *),Edit,Write,Read,Glob,Grep,Agent"
```

The skill's first call creates the run: `sdd-amber rebuild next` prints the first step (real output):

```json
{
  "schema": "sdd-amber/run-step",
  "schemaVersion": 1,
  "kind": "rebuild",
  "command": "next",
  "status": "running",
  "reason": null,
  "step": {
    "n": 1,
    "total": 25,
    "id": "setup",
    "label": "0 setup",
    "phase": "setup",
    "area": null,
    "state": "running",
    "attempt": 1,
    "maxAttempts": 3
  },
  "agent": null,
  "model": null,
  "modelAlias": null,
  "instructionFile": "setup.md",
  "instruction": "…/skills/rebuild/phases/setup.md",
  "lastFailure": null,
  "inputs": { "canary": ".amber/.guard-canary" },
  "gate": null,
  "result": null,
  "report": null,
  "progress": { "steps": 0, "rules": 0, "rulesTotal": 41 },
  "changed": [".amber/progress.json", ".amber/rebuild-progress.md", ".amber/rebuild-state.json"],
  "then": "sdd-amber rebuild next"
}
```

With `pauseAfterArchitect: true` the run pauses after the architecture phase: `nextAction` becomes `resume-run`, a person reviews `.amber/layers/tech/`, then `sdd-amber rebuild resume` (or the headless command again) continues. Watch the run with recipe 7. To stop a run from outside: `sdd-amber rebuild pause --json`.

## 7. A progress monitor for `implement` and rebuild runs

**Idea:** `progress.json` has everything a status board needs: phase, area, step counts, percentages and the estimate. The monitor prints one line and raises an alarm for `paused`, `blocked` and *stalled* runs. It reads only the file, so it is cheap enough to run every few seconds.

```sh
./progress-monitor.sh .amber/progress.json        # or the project directory
```

With a run in the middle of `green` (fixture [examples/fixtures/progress-running.json](../../examples/integration/fixtures/progress-running.json), a clock of 10:00 so that it is fresh):

```text
implement running 55% phase=green area=area:fees steps 5/9 rules 1/3 estimate 1150s finish 2026-12-21T10:00:22+01:00 (low confidence)
```

(exit `0`). The same file read at 11:30, almost two hours after `updatedAt` (the limit is the longest step duration of the run, 488 s, plus 15 minutes):

```text
implement running 55% phase=green area=area:fees steps 5/9 rules 1/3 estimate 1150s finish 2026-12-21T10:00:22+01:00 (low confidence)
ALARM stalled: no update for 6528 s (limit 1388 s)
```

(exit `22`). The other alarms, from `progress-paused.json` and `progress-blocked.json`:

```text
implement paused 55% phase=green area=area:fees steps 5/9 rules 1/3 estimate 1150s finish 2026-12-21T10:00:22+01:00 (low confidence)
ALARM paused: stopped without progress
implement blocked 55% phase=green area=area:fees steps 5/9 rules 1/3 estimate 1150s finish 2026-12-21T10:00:22+01:00 (low confidence)
ALARM blocked: area:fees: 3 attempts failed in green
```

| Exit code | Meaning |
|---|---|
| `0` | running normally, or done |
| `20` | paused (the `reason` says why; `resume-run` is the `nextAction`) |
| `21` | blocked (a person must act: `fix-blocked`) |
| `22` | stalled (`running`, but no update for longest step + 15 minutes) |
| `23` | aborted |
| `2` | no `progress.json` (no run yet) |

`--now <ISO 8601>` fixes the clock (the examples use it so that they are repeatable); the default is the current time. The estimate is shown as the plugin writes it — `confidence` says how much to trust it, it is never a promise. For a live check instead of the file, `sdd-amber implement status --json` / `rebuild status --json` print the same document with `"stalled": true|false` already computed. A real rebuild that was started and then paused gives (script run against the target of recipe 6):

```text
rebuild paused 4% phase=setup area=- steps 1/25 rules 0/41 estimate none
ALARM paused: paused by the user
```
