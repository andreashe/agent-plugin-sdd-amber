# The command line

`sdd-amber <command> [arguments]` is one program, run from the project directory (or with `-C <dir>` in front of the command: `sdd-amber -C /work/club status --json`). **Every command offers `--json`.** No command uses the network or performs a git write operation, and files are written atomically.

Project commands from `amber.json` (test command, lint, golden, API export) run as soon as they are set; let only trusted people change that file ([why](../user/configuration.md#who-may-change-amberjson)).

## Exit codes

| Code | Meaning |
|---|---|
| `0` | pass |
| `1` | fail: a check found a problem (validation errors, an unknown reference, an invalid answer) |
| `2` | the command could not run: wrong arguments, no blueprint, no run to act on |
| `3` | unverified: nothing failed, but something could not be checked (no adapter configured) |
| `10`, `11` | **`inbox status` only:** `10` = `needs-user` (a question waits for a person), `11` = `needs-resolve`; `0` for `empty` and `idle` |

So a loop around `inbox status` must accept 0, 10 and 11 as normal results. With `--exit-zero` the command always exits 0 when it ran (the skills use this, because Claude Code shows every non-zero exit as a failed command).

Every command that exits non-zero also appends a line to `.amber/.state/errors.jsonl` (`at`, `command`, `args`, `exitCode`, `message`).

## The error document

With `--json` a failing command still prints a JSON document (on standard output) and then exits non-zero:

```json
{
  "schema": "sdd-amber/error",
  "schemaVersion": 1,
  "error": {
    "code": "answer-invalid",
    "message": "Q1: unknown option key z (options: a, b, c)",
    "ref": "question:Q1"
  }
}
```

`code` is a stable short word (`no-blueprint`, `unknown-ref`, `unknown-question`, `answer-invalid`, `no-run`, `rebuild-config-missing`, `import-empty`, …), `message` is for people, `ref` names the entry concerned or is `null`. A program branches on the exit code first, then on `code`.

## Reading commands

| Command | What it prints | Exit codes |
|---|---|---|
| `sdd-amber status --json [--area <id>] [--run-tests]` | the `status` document, computed now (`--write` only refreshes `.amber/status.json`) | 0; 2 |
| `sdd-amber inbox status --json [--write] [--exit-zero]` | the `inbox-status` document, computed now; refreshes the file | 0 empty/idle, **10**, **11**; 2 |
| `sdd-amber audit status --json [--feature E00002] [--open]` | the `audit-index` document, computed now; `--open` only features not done | 0; 2 |
| `sdd-amber audit coverage --json [--all] [--feature E00002] [--run-tests]` | the `audit-coverage` document: which requirements of the next release are proven, and why not ([requirement-coverage.md](requirement-coverage.md)) | 0 all proven; **1** gaps; 3 tests could not run |
| `sdd-amber audit lines <inbox file> --json [--exit-zero]` | the `audit-lines` document: which lines of a wish are covered and confirmed | 0 all; **1** gaps |
| `sdd-amber audit show E00002 --json` | one event as a `get` document | 0; 1 unknown event |
| `sdd-amber get <ref> --json` | any reference resolved ([references.md](references.md)) | 0; 1 unknown ref |
| `sdd-amber export --json` | the whole blueprint with links | 0; 2 |
| `sdd-amber validate --json` | `validate` document: `result` (`pass`/`fail`), `counts`, `errors[]`, `warnings[]` | 0 pass; **1** errors |
| `sdd-amber implement status --json [--rules]` | the `progress` document plus `stalled` | 0; 2 no run |
| `sdd-amber rebuild status --json [--rules]` | the same for a rebuild | 0; 2 no run |
| `sdd-amber arch status [<id>] --json` | architecture comparisons and their state | 0; 2 |
| `sdd-amber decision show D00003 --json` | one decision | 0; 1 |
| `sdd-amber preflight --skill <name> --json` | interpreter, blueprint, format check, inbox (`inbox.waiting`: files with new wishes, IDs of answered questions), `resolveFirst` (true: `implement` runs `resolve` before it builds), runs | 0; 2 |
| `sdd-amber index --check --json` | exits 1 when a generated file is stale; changes nothing | 0; 1 |

`validate` — real output for the club project (one warning, no errors):

```json
{
  "schema": "sdd-amber/validate",
  "schemaVersion": 1,
  "result": "pass",
  "counts": {
    "errors": 0,
    "warnings": 1
  },
  "errors": [],
  "warnings": [
    {
      "severity": "warning",
      "code": "rule-without-origin",
      "message": "1 non-removed rules in events are mentioned by no audit event (events-5)",
      "path": ".amber/behavior/events/spec.md",
      "line": null,
      "refs": ["events-5"]
    }
  ]
}
```

After pointing `fees-7` at a decision that does not exist, the same command exits `1` with `"result": "fail"` and entries like `{ "severity": "error", "code": "rule-decision-missing", "message": "fees-7 references decision D99999, which does not exist", "path": ".amber/behavior/fees/spec.md", "line": 17, "refs": ["fees-7"] }`.

`status --json` prints the document shown in [status.md](files/status.md); `inbox status --json` the one in [inbox-status.md](files/inbox-status.md), with exit code `10` in the example.

## Acting commands (no model)

| Command | Effect | Exit codes |
|---|---|---|
| `sdd-amber inbox add (--text "<t>" \| --file <path>) [--kind note\|feature] [--areas a,b] [--source <name>] --json` | new inbox note with a correct header; `source` = the calling system, default `external` | 0; 2 wrong arguments |
| `sdd-amber inbox answer Q7 --select a,c [Q8 --none] [Q9 --text "<t>"] [Q10 --other "<t>"] [Q11 --skip] [Q12 --drop] [Q13 --clear] --json` | answers one or several questions in one call; atomic | 0; 1 invalid answer |
| `sdd-amber inbox take-requests --json` | a pending `requests.md` becomes `request-<date>-<n>.md`; with `inbox.requestJson` also takes over answers and requests of [request.json](files/request.md) (`requestJson`: `answered`, `notes`, `problems`) | 0 |
| `sdd-amber inbox archive [--answered-questions] [<files>] --json` | moves processed files into `inbox/archive/<date>/`; a wish with uncovered lines is refused, `--accept-gaps` overrides this as a person's decision | 0; 1 refused (`wish-not-covered`) |
| `sdd-amber implement pause\|resume\|abort --json` | controls a run (`abort` keeps all rules as they are) | 0; 2 no run |
| `sdd-amber rebuild pause\|resume --json` | controls a rebuild | 0; 2 no run |
| `sdd-amber rebuild export --json` | in the old project: writes everything a rebuild needs into `.amber/rebuild/export/` ([recipes.md](recipes.md), recipe 6) | 0; 1 validation errors or an active run (`stop`, `errors`), nothing written |
| `sdd-amber rebuild import [--check] [--change <aspect>[=<wish>]]… [--answers <file>] [--replace] --json` | in the new project: prepares the rebuild from `.amber/rebuild/import/`; `--check` only shows the export | 0; 1 refused, nothing changed; 2 no blueprint or answers unreadable |
| `sdd-amber rebuild config --json` | prints `.amber/rebuild.md` as JSON | 0; 1 invalid; 2 missing |
| `sdd-amber lock-tests on\|off --json` | protects all tests against edits (refused during a rebuild) | 0; 1 |
| `sdd-amber notify send [--target <name>] [--dry-run] --json` | sends all selected documents to the active [notification targets](agentcore/notifications.md) now; `--dry-run` only shows the messages | 0; 1 a delivery failed |
| `sdd-amber notify status --json` | per target: active or why not, last delivery, last error | 0 |
| `sdd-amber notify session [<id>\|--clear] --json` | records, shows or forgets the [runtime session](agentcore/session.md) | 0; 1 invalid ID |
| `sdd-amber index --json` | regenerates decision indexes, `audit/index.json` and the README block | 0 |
| `sdd-amber last-run --skill <s> --result ok\|partial\|blocked\|stopped --summary "<t>" [--changed <refs>] [--questions <refs>]` | writes a last-run file (skills call this; programs normally only read it) | 0; 2 |

`inbox add` — real output (the note is named after the calling system, the date and a counter):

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

`inbox answer` takes the question ID followed by exactly one of: `--select <keys>` (`a` or `a,c` for multi-select), `--none` (for questions that allow "none"), `--text <text>` (free-text questions), `--other <text>`, `--skip`, `--drop`, `--clear`. Several questions are answered in one call. The output is a `command-result` with `changed` and `questions` (the answered questions as in `inbox-status`, `answerState` now `answered`):

```text
$ sdd-amber inbox answer Q1 --select b Q2 --select a,b Q3 --text "Street, number, postcode and city as separate fields" --json
→ exit 0, "changed": [".amber/inbox/questions.md"], questions[0].answer = {"keys":["b"]}, questions[1].answer = {"keys":["a","b"]}, …
$ sdd-amber inbox answer Q1 --select z --json     → exit 1, error code "answer-invalid" (document above)
$ sdd-amber inbox answer Q9 --select a --json     → exit 1, error code "unknown-question"
```

Afterwards `sdd-amber inbox status --json` reports `state: "needs-resolve"` (exit `11`) when all questions are answered and items wait. A run command with no run:

```json
{
  "schema": "sdd-amber/error",
  "schemaVersion": 1,
  "error": {
    "code": "no-run",
    "message": "no implement run exists in /home/me/work/club-manager; start one with `sdd-amber implement start`",
    "ref": null
  }
}
```

Run-control commands (`next`, `advance`, `pause`, `resume` of `implement` and `rebuild`) print a `run-step` document. The model-driven skills call `next`/`advance`; an external system only needs `pause`, `resume`, `abort` and `status`. After `rebuild pause`:

```text
{ "schema": "sdd-amber/run-step", "schemaVersion": 1, "kind": "rebuild", "command": "pause",
  "status": "paused", "reason": "paused by the user",
  "step": { "n": 1, "total": 25, "id": "setup", "label": "0 setup", "phase": "setup", "area": null,
            "state": "running", "attempt": 1, "maxAttempts": 3 }, … }
```

## What is not here

Rules, decisions and events are **never written from outside**. There is no command to add a rule: wishes go through `inbox add`, and the skill `resolve` turns them into rules, decisions and events with the readiness check and the audit trail. The skills `init`, `presets`, `extract`, `resolve`, `implement`, `review`, `release`, `migrate`, `architect`, `rebuild-config` and `rebuild` need a model; see [headless-skills.md](headless-skills.md).
