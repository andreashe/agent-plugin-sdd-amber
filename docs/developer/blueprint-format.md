# Blueprint format

This page defines the exact files of a blueprint (`.amber/`), **format version 1**. The CLI parses these files strictly. `sdd-amber validate` reports every deviation. Examples use the `examples/club-manager` project.

Parsers live in `scripts/sdd_amber/blueprint/` (`spec.py`, `decisions.py`, `inbox.py`, `audit.py`, `golden.py`, `comparisons.py`, `config.py`, `overview.py`, `rulebook.py`). Parsers only read. Writers are in `decision_ops.py`, `index.py`, `inbox/ops.py`, `audit/events.py` and `cli/promote.py`.

## Folder layout

```
my-project/
+-- CLAUDE.md, AGENTS.md            one reference block each
+-- .amber/
    +-- README.md                   rulebook (managed + generated + project part)
    +-- amber.json                  format version and settings
    +-- .gitignore                  .state/  status.json  progress.json  inbox/status.json
    +-- status.json, progress.json  generated, never committed
    +-- .state/                     local runtime state, never committed
    +-- rebuild/import/             exchange folder: a rebuild export copied here, plus own material
    +-- rebuild/export/             written by rebuild-export, never committed
    +-- rebuild.md                  only after rebuild-import
    +-- rebuild-state.json, rebuild-progress.md, rebuild-verdicts.json   only in a rebuild target
    +-- .lock-tests                 test protection list
    +-- audit/                      immutable event files + generated index
    +-- inbox/                      requests.md, questions.md, notes, archive/, status.json
    +-- behavior/overview.md        areas table
    +-- behavior/<area>/            spec.md, decisions/, examples/, attachments/
    +-- layers/<layer>/             spec.md, decisions/ (tech also comparisons/)
```

Every area and layer has exactly `spec.md` and `decisions/index.md`. `data`, `api` and `integrations` exist in every blueprint. Area and layer IDs match `[a-z][a-z0-9]*(-[a-z0-9]+)*`, are at most 30 characters and are unique across areas and layers. They are never renamed: create a new area, mark the rules in the old one as removed, add them to the new one and record a decision.

`.state/` holds no part of the blueprint and can be deleted at any time. A running `implement` run then has to be started again, and backups of a migration are gone.

**Generated, owned and managed files**

| File | Who writes it | Hand edits |
|---|---|---|
| `decisions/index.md`, `audit/index.json`, `audit/index.md` | `sdd-amber index` | never (validate warns when stale) |
| `.amber/README.md` generated block | `sdd-amber index` | never |
| `.amber/README.md` managed block | plugin, replaced by `migrate` | never |
| `.amber/README.md` project part, `spec.md`, decision text, `overview.md` | people and skills | yes |
| `status.json`, `inbox/status.json`, `progress.json` | CLI | never |
| `inbox/request.json` (optional) | CLI; other systems fill in `answer` and `requests` | only these two |
| `runtime-session-id` (optional) | `notify session` | never |
| `audit/evidence.json` | implement, rebuild, `rules promote --evidence`, `inbox archive`, `changelog --accept-open` | never |
| `audit/E*.md` | `audit new`, `arch record`, rebuild | never (immutable) |
| `.state/**`, `rebuild-state.json`, `rebuild-progress.md`, `.lock-tests` | CLI | never (guard denies) |

## `overview.md`

```markdown
# Club Manager

## What and why
Two to five sentences.

## Areas
| Area         | Description                                   | Keywords                         |
|--------------|-----------------------------------------------|----------------------------------|
| members      | Who is a member and how membership changes.   | join, leave, family, address     |
| fees         | What members pay and when.                    | fee, discount, billing           |

## Cross-cutting behavior
Optional.
```

An area folder missing from the table, or a table row without a folder, is a validation error. The first-sentence rule: the area's description is one line.

## `spec.md`

```markdown
# Fees

<!-- amber:area id=fees -->

## Purpose
## Rules
| ID     | Rule                                              | Status      | Since      | Verify | Decision |
|--------|---------------------------------------------------|-------------|------------|--------|----------|
| fees-1 | A child pays 30 EUR per year.                     | implemented | 1.0.0      | test   | —        |
| fees-4 | ~~Fees are billed pro rata per month.~~           | removed     | 1.0.0      | test   | D00001, D00003 |

## Fixed requirements
| ID      | Requirement | Status | Since | Verify | Source |
## Rationale
| Rules          | Reason                                 | Basis      | Origin |
| fees-3         | Late joiners should not pay for ...    | stated     | E00001 |
## Out of scope
## Open points
```

Layer specs carry `<!-- amber:layer id=tech -->` and an extra `## Current tools (replaceable)` section after `## Rules`.

| Column | Values and rules |
|---|---|
| ID | `<area>-<n>` (rule), `<area>-F<n>` (fixed requirement). `n` has no leading zeros. IDs are never reused or renumbered; next = highest ever used + 1. |
| Status | `planned`, `implemented`, `shortcut`, `removed` |
| Since | `—` while `planned`; `unreleased` once implemented; version number after `release` |
| Verify | `test` (default) or `review` |
| Decision | `—` or decision IDs separated by commas. A `shortcut` rule needs a decision with status `shortcut`; a `removed` rule needs the removing decision. |
| Source | fixed requirements only: who, when, which document |

Table rules:

- A literal `|` in a cell is written `\|`.
- A removed rule keeps its row, with the text struck through (`~~text~~`).
- A change that alters behavior never edits a rule in place: the old rule becomes `removed`, a new rule gets a new ID, a decision links both.
- `Rationale.Basis` is `stated`, `derived` or `not stated`. `Origin` is an event or decision ID or `—`.
- Literal material of a fixed requirement lives under `attachments/`.

Parsing is done by `blueprint/mdtable.py` (escaped pipes, strike-through) and `blueprint/spec.py`.

## Decision records

```markdown
# D00003 – Half fee for members joining from July

- Status: accepted
- Date: 2026-11-02
- Version: 1.2.0
- Origin: user
- Supersedes: D00001
- Rules: fees-3, fees-4

## Context
## Decision
## Consequences
## Alternatives considered
```

- Header keys are exactly these, in this order. The title line uses an en dash.
- `Status`: `accepted`, `superseded by D<nnnnn>`, `rejected`, `shortcut`. `Origin`: `user` or `ai`.
- File name `D00003-short-kebab-title.md`. IDs are global per blueprint, five digits, allocated only by `decision new`. Beyond `D99999` they simply grow.
- After creation only `Status:` (to `superseded by ...`) and `Version:` (once, by `release`) may change.
- The record lives in the folder of the first rule it names, or the area it is mainly about.
- `decisions/index.md` is a generated table `ID | Title | Status | Version`.
- Supersede links must work in both directions; cycles are errors. `decision renumber` works only for `Version: unreleased` and updates every reference.

## Inbox

### Files and header

```
inbox/requests.md          the user's standard file (template, see below)
inbox/request-<date>-<n>.md   taken-over content, source: human
inbox/questions.md         generated by resolve
inbox/extract-fees-02.md   findings
inbox/status.json          generated
inbox/archive/<date>/      never read again
```

`requests.md` template (exactly this):

```markdown
# Requests

<!-- Write new features, changes or corrections below this line, in your own words.
     Several wishes are fine. Then run /sdd-amber:resolve.
     This file is emptied again once its content has been taken over. -->
```

It is *pending* when its content differs from the template after whitespace normalisation, else *blank*.

Header of every inbox file written by a skill, agent or script. A file without header counts as `source: human`, `kind: note`.

```markdown
---
source: extract
date: 2026-12-21
kind: finding
areas: fees, members
---
```

- `source`: `human`, `extract`, `review`, `rebuild`, `presets`, `migrate`, `resolve`, `hook`, `implement`, `architect` (D00097), `external` (default of `inbox add`).
- `kind`: `note`, `feature`, `finding`, `question`, `report`. `areas`: comma-separated IDs, may be empty.

### Finding block

```markdown
### F-fees-02-014: Members joining from July pay half the yearly fee
- Area: fees
- Type: rule
- Class: intended
- Evidence: src/fees/calc.py:42 (comment "half fee from July"); tests/test_fees.py:88
- Proposed text: Members joining from July onwards pay half the yearly fee.
- Reason: Late joiners should not pay for months they cannot use (derived from the comment).
- Notes: The code compares against month >= 7.
```

`Type`: `rule`, `fixed-requirement`, `contract`, `data`, `layer:<id>`, `decision`, `test-proposal`, `problem`. `Class`: `intended`, `unclear`, `suspicious`. `Evidence` is mandatory. `Reason` is optional.

### `questions.md` and the answer grammar

```markdown
## Q7 [fees] Should late joiners pay half the fee or a monthly share?
- Select: one
- Context: The code halves the fee from July.
- Evidence: src/fees/calc.py:42; extract-fees-02.md#F-fees-02-014
- Options:
  - a: half fee from July
  - b: monthly pro rata
- Suggested: a
- Answer:
```

| Rule | Detail |
|---|---|
| IDs | `Q<n>`, unique for the whole life of the blueprint. The resolver writes `## Q? [area] ...`; `inbox number` replaces `Q?` from `amber.json` → `counters.question`. |
| `Select` | mandatory: `one`, `many`, `text`. `text` has no `Options`. |
| Options | one per line `  - <key>: <label>`, keys `a`-`z` in order, at most 26, single-line labels |
| `Select: one` | `Answer: b` |
| `Select: many` | `Answer: a, c`; `Answer: none` selects nothing |
| `Select: text` | any single line |
| other | for `one` and `many`: `Answer: other: <text>` |
| all kinds | empty = unanswered, `skip` = later round, `drop` = discard without a blueprint change |

An answer that breaks the grammar is reported as *invalid* by `inbox status` and counts as unanswered.

### `inbox/status.json`

Schema `sdd-amber/inbox-status` (see `templates/schemas/inbox-status.schema.json`). Key parts: `state`, `counts`, `nextAction`, `questions[]` (with `answerCommand`), `items[]`.

`state` is the first match of: `needs-user` (a question is unanswered or invalid), `needs-resolve` (answered questions, unprocessed items or a pending `requests.md`), `empty`, `idle` (only skipped questions). Exit codes of `inbox status`: 0 empty/idle, 10 `needs-user`, 11 `needs-resolve`, 2 could not run. The inbox is *empty* when it holds no file besides `archive/`, `status.json` and a blank `requests.md`.

## Audit events

Files `audit/E<nnnnn>-<kind>-<short-title>.md`. Immutable. Created only by the CLI.

```markdown
# E00002 – Family discount

- Kind: feature
- Date: 2026-12-21
- Source: inbox:archive/2026-12-21/request-2026-12-21-1.md
- Areas: fees, members
- Rules: fees-7, fees-8, members-4
- Decisions: D00009
- Comparison: —
- Relates to: —

## Summary
## Business reason
## Requirements
| ID | Requirement | Reason | From source | Rules |
## Readiness
## Derived rules
| Rule | Text when recorded |
## Assumptions
```

| Kind | Created when |
|---|---|
| `feature` | a request leads to new rules (path A or resolve) |
| `feature-change` | an earlier feature is changed or dropped (needs `Relates to`) |
| `baseline` | `resolve` applies rules confirmed from `extract` |
| `architecture` | `arch record`, or a technology prescribed by the user |
| `rebuild` | a rebuild finishes |

- Header keys are exactly these, in this order; unused keys hold `—`.
- **No user wording.** `Summary` and requirements are new text. The CLI rejects a requirement equal to a source line (after normalisation) or sharing a run of eight words with it (words in backticks are ignored).
- **Requirement IDs** `<event>.R<n>` are assigned by the CLI. Each requirement maps to at least one rule or is out of scope; each new rule is implied by a requirement.
- `architecture` events have the sections `Question`, `Result`, `Why` (generated by `arch record`).
- **Status is computed**, never stored. Feature: `done`, `done-with-shortcuts`, `partial`, `planned`, `dropped`. Requirement: those plus `covered`.
- `audit/index.json` (schema `sdd-amber/audit-index`) is deterministic: no timestamps, sorted by ID.

Requirements file for `audit new --requirements-file`:

```json
[{ "text": "A family of at least three members receives a 20% reduction.",
   "reason": null, "from": { "source": 0, "lines": [1, 2] },
   "type": "rule", "rules": ["fees-7"], "covered": [] }]
```

`type` is `rule`, `fixed`, `layer:<id>` or `out-of-scope`.

## Golden cases

`behavior/<area>/examples/<case>/case.json`:

```json
{
  "description": "Bank export for two adult members.",
  "rules": ["fees-F1"],
  "input": "input.csv",
  "expected": "expected.xml",
  "compare": "bytes",
  "args": { "format": "xyz" }
}
```

`compare`: `bytes` (default), `text` (line endings normalised), `json` (same data). `args` is free-form for the adapter. Names in `input` and `expected` must exist in the folder. Schema: `case.schema.json`.

## Architecture comparison folder

`layers/tech/comparisons/A<nnnnn>/` holds `brief.md`, `state.json` (schema `sdd-amber/arch-state`), `variant-a.json` .. `variant-c.json` (`variant.schema.json`), `metrics.json`, `scores-1.json` .. `scores-3.json` (`scores.schema.json`) and `result.md`. `result.md` starts with header lines the parser reads:

```
- Winner: b
- Decision: D00012
- Passes agreed: yes | no | not judged
- Tie-break: none | structure | build-effort | scenario-average | variant-a
```

## `rebuild.md`

Parsed strictly: `## ` headings, `key: value` lines, a numbered build order. Unknown keys are errors.

```markdown
# Rebuild configuration
Created: 2026-12-21   Blueprint format: 1   Source version: 1.4.0

## Layers
behavior:          keep (always)
layers/design:     keep
layers/tech:       free

## Models
architect: opus
judge:     sonnet
tests:     sonnet
implement: sonnet
verify:    sonnet
review:    opus

## Options
source:                /home/me/work/my-project
old-code:              reference-only
target:                ../my-project-rebuild
pause-after-architect: yes
review-at-end:         yes
shortcuts:             keep
inbox-override:        no

## Build order
1. data
2. members
```

The JSON form (`rebuild config --json`) uses camelCase keys and plain layer IDs (D00082); schema `rebuild-config.schema.json`.

## `amber.json`

Key order is fixed; unknown keys are preserved; two-space indent, trailing newline.

| Key | Meaning |
|---|---|
| `formatVersion` | integer, 1 |
| `projectVersion` | last released version, `0.0.0` before the first |
| `layers` | layer IDs, must match `layers/` folders |
| `areaPaths` | area ID → globs of its source files; without an entry the folder-name fallback applies |
| `testPaths` | globs of all test files |
| `testCommand` | argument list or `null` |
| `testReport` | `null` or `{ "format": "junit", "path": ... }` (enables precise mode) |
| `testRuleTagPattern` | Python regex with named group `rule` |
| `models` | aliases for `extract`, `resolve`, `review`, `architect`, `judge`, `tests`, `implement`: `haiku`, `sonnet`, `opus`, `fable`, `inherit` |
| `architecture` | `maxVariants` (1-3), `areaSpread`, `weights` (K2-K8), `tieMargin` |
| `lintOnEdit`, `lintRules`, `lintCheckCommand` | lint on edit; `{file}` is replaced by the edited file |
| `goldenCommand` | argument list with `{case}` and `{actual}`, or `null` |
| `apiExportCommand` | command printing OpenAPI JSON, or `null` |
| `presetSources` | local directories with team presets |
| `installedPresets` | written by `presets` |
| `hooks` | `sessionStart`, `stopCheck`, `testGuard`; missing = true |
| `extract` | `chunkTokens`, `parallel`, `exclude` |
| `rebuild` | `maxAttempts`, `protectedPaths` |
| `resolve` | `confirmFeatures`, `requireReasons`, `wishCheck` (missing = true) |
| `implement` | `reviewRounds`; `testStrength` with `enabled` (missing = false), `mutations`, `maxMinutes` |
| `release` | `requireCoverage` (missing = true) |
| `counters` | `question`, written by the CLI only |

All commands are argument lists, never shell strings. Paths use forward slashes. Globs: `*`, `**`, `?`, `{a,b}`.

**Project commands.** The five keys `testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand` are used as soon as they are set, and switched-on `notifications` are sent at once (D00138). There is no confirmation: whoever can change `amber.json` decides what runs. Protect the file with a review rule, see [configuration.md](../user/configuration.md#who-may-change-amberjson).

## Rulebook `.amber/README.md`

```
# Working with this blueprint
<!-- amber:managed:start version=1 -->     replaced as a whole by migrate
<!-- amber:managed:end -->
## Areas and layers
<!-- amber:generated:start -->             rewritten by `sdd-amber index`
<!-- amber:generated:end -->
## Project-specific rules                   owned by the project
```

At most 150 lines (validate warns above).

## `CLAUDE.md` and `AGENTS.md` reference

Between `<!-- sdd-amber -->` and `<!-- /sdd-amber -->`. In `CLAUDE.md` the block imports the rulebook with `@.amber/README.md`; in `AGENTS.md` it only says to read it. `init` replaces the block idempotently.

## Format versioning and `migrate`

- This is **format version 1**. The constant `SUPPORTED_FORMAT_VERSION` is in `scripts/sdd_amber/__init__.py`.
- Lower version: the session start and the start check of every skill (`preflight`) migrate by themselves, after a backup (`migrate/auto.py`, D00123). They do a dry run first and leave the project alone when a step is missing or fails; then `validate` and `preflight` say `needs-migrate`, and `/sdd-amber:migrate` shows the reason. The managed block of the rulebook is refreshed the same way, but never replaced by a lower version.
- Higher version: written by a newer plugin. Skills stop with "update the plugin", hooks do nothing.
- `migrate` copies `.amber/` to `.amber/.state/backup-<timestamp>/`, applies steps in order, then replaces the managed block of the rulebook. `--dry-run` shows the plan.
- A step is registered with `register_step(<target version>, fn)` in `migrate/steps.py`. The table is empty for version 1. A missing step blocks the migration (D00068).
- When a Markdown format changes: raise `formatVersion`, write a step, keep the JSON views stable. JSON documents change only by adding fields within a `schemaVersion`.

## JSON schemas

Every JSON file and every `--json` output has a schema in `templates/schemas/<name>.schema.json`. The validator in `machine/validator.py` supports the subset used there (see `templates/schemas/README.md`): no `$ref` outside `$defs`, nullable written as `anyOf`. Documents start with `schema` (`sdd-amber/<name>`) and `schemaVersion`; fields are only added within a version. The list with versions is in [docs/integration/schemas.md](../integration/schemas.md).

| Group | Schemas |
|---|---|
| Project files | `amber`, `status`, `inbox-status`, `audit-index`, `evidence`, `progress`, `last-run`, `log-entry`, `case`, `preset` |
| Runs | `rebuild-config`, `rebuild-state`, `rebuild-verdicts`, `rebuild-export`, `rebuild-import-check`, `implement-state`, `run-step` |
| Architecture | `variant`, `metrics`, `scores`, `arch-state`, `arch-status` |
| Command output | `command-result`, `check-result`, `error`, `validate`, `preflight`, `detect`, `get`, `export`, `decision`, `inventory`, `history-extract`, `audit-coverage`, `audit-lines`, `changelog`, `migrate`, `presets-list`, `presets-install` |
| `--answers` files | `answers-init`, `answers-presets`, `answers-extract`, `answers-resolve`, `answers-rebuild-import`, `answers-release` |

Add a schema together with the code that writes the document. The test suite validates real outputs against them (`tests/test_machine_interface.py`).
