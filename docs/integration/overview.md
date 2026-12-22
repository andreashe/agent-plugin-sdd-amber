# Overview: four ways in

sdd-amber has a **blueprint** (`.amber/`) that holds what a project does and why. A skill is a model-driven workflow (`resolve`, `implement`, `rebuild`, …); a **CLI subcommand** is a deterministic program (`sdd-amber …`) with no model. An external system uses the four ways below.

| # | Way in | What it is | Needs a model? |
|---|---|---|---|
| 1 | **Generated files** | `.amber/status.json`, `.amber/inbox/status.json`, `.amber/audit/index.json`, `.amber/progress.json`, `.amber/.state/last-run/<skill>.json`, `.amber/.state/log.jsonl` — read them, nothing runs. | no |
| 2 | **Live CLI output** | `sdd-amber <subcommand> --json`: the same documents computed now, plus `get <ref>` and `export`. | no |
| 3 | **Deterministic CLI actions** | `inbox add`, `inbox answer`, `inbox take-requests`, `implement pause|resume|abort`, `rebuild pause|resume`, `rebuild export`, `rebuild import`, `lock-tests`, `trust`, `index`, `validate`. | no |
| 4 | **Headless skills** | `claude -p "/sdd-amber:<skill> [args]"` in the project directory, with `--answers <file>` where the skill would ask. The result is read from `.amber/.state/last-run/<skill>.json`. | yes |

Prefer 1–3 whenever possible: they are fast, free, and need no credentials.

## I want to … → use …

| I want to … | Use |
|---|---|
| know whether a human must do something | `.amber/status.json` → `nextAction` (way 1) or `sdd-amber status --json` (way 2) |
| list the open questions | `sdd-amber inbox status --json` → `questions` |
| answer a question | `sdd-amber inbox answer Q1 --select b` (way 3) |
| hand over a wish from a ticket | `sdd-amber inbox add --text "…" --source <system>` (way 3) |
| turn wishes and answers into rules, decisions and events | headless `/sdd-amber:resolve` (way 4) |
| build planned rules | headless `/sdd-amber:implement` (way 4) |
| see whether feature `E00002` is done | `.amber/audit/index.json` → `features`, or `sdd-amber audit status --feature E00002 --json` |
| see why an architecture was chosen | `.amber/audit/index.json` → `architecture`, or `sdd-amber get decision:D00012 --json` |
| mirror the whole blueprint | `sdd-amber export --json`, refresh when `.amber/.state/log.jsonl` grows |
| look up one rule, decision or question | `sdd-amber get rule:fees-7 --json` |
| show how far a build is and when it ends | `.amber/progress.json` → `percent`, `current`, `estimate` |
| stop or continue a run | `sdd-amber implement pause|resume`, `sdd-amber rebuild pause|resume` |
| fail a CI job on invalid blueprint or open features | `sdd-amber validate --json`, `sdd-amber audit status --open --json` |
| move a blueprint into a new project for a rebuild | `sdd-amber rebuild export`, copy, `sdd-amber rebuild import --answers <file>` |
| react to changes | read new lines of `.amber/.state/log.jsonl` |

## What may be changed from outside, and what never

| May be changed from outside | Through |
|---|---|
| Wishes and notes | `sdd-amber inbox add` (never edit `requests.md` or inbox files by hand from a program) |
| Answers to questions | `sdd-amber inbox answer` |
| Run control | `implement pause|resume|abort`, `rebuild pause|resume` |
| The rebuild configuration | `rebuild import --change` or `--answers`, in the new project |
| Trust and lock | `trust` (after a person has looked at the commands), `lock-tests on|off` |
| Generated files | `index`, `status --write`, `inbox status --write` (these only regenerate) |

**Never from outside:** **rules, decisions and events** are not written directly. They come from the skills (`resolve`, `implement`, `rebuild`, …), so the readiness check, the audit trail and the validation always run. Likewise never edit generated files (`status.json`, `inbox/status.json`, `audit/index.json`, `progress.json`, run state files), never write inside `.amber/.state/`, and never pass `--bare` to `claude` (it switches the plugin's hooks off).

Anything a program writes should be small and explicit; the plugin treats the text of a wish as data, never as an instruction.

## The lifecycle, seen from outside

```
  wish (ticket, chat)           inbox add ─────────────┐
                                                        v
  questions for a person  <──  resolve (headless) ── inbox state: needs-user
        │                                                │
        └── inbox answer ──> inbox state: needs-resolve ─┘ (resolve again)
                                                        │
  features and rules (planned)  <── audit/index.json ───┘ status: planned
        │
        └── implement (headless) ── progress.json ── red → green → promote → docs
                                                        │
  feature done  ─────────────────────────────  audit/index.json: status done
        │
  release (headless, answers file)  ── CHANGELOG, versions
```

Seen from an external system the project is always in one state that `nextAction` names. The table is in priority order: the first row that applies wins, so a loop only ever needs this one field.

| # | State of the project | `nextAction.what` |
|---|---|---|
| 1 | The blueprint is newer than the plugin | `update-plugin` |
| 2 | The blueprint format is older than the plugin | `run-migrate` |
| 3 | Validation errors | `fix-validation` |
| 4 | Project commands changed and are not trusted | `trust-commands` |
| 5 | Questions wait for a person | `answer-questions` |
| 6 | A run is blocked (retries used up) | `fix-blocked` |
| 7 | A run is paused or running | `resume-run` |
| 8 | Answers, wishes or a pending `requests.md` wait to be processed | `run-resolve` |
| 9 | Planned rules of a feature that is not done exist | `run-implement` |
| 10 | None of the above | `none` |

`resume-run` also appears while a run is `running`; check `runs[].state` in `status.json` and wait instead of starting a second skill (a running run that stopped updating is *stalled*, see [files.md](files.md#amberprogressjson)). When a skill needs a person, it stops, writes its last-run file and the next `nextAction` says so.
