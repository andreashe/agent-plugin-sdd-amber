# The CLI (`scripts/sdd_amber/`)

All deterministic work is done by one program: `sdd-amber <subcommand>`. Python 3.9+, standard library only. This page covers the design, how to add a subcommand, the conventions, every command group, and the run engines (rebuild, implement) and the architecture comparison.

## Design

- **One program, one parser.** Skills, agents and hooks call the same `sdd-amber`. One permission rule (`Bash(sdd-amber *)`) covers it.
- **No git writes, no model calls, no network outside `notify/`.** Read-only git is used by `inventory` and `release` only.
- **Every command has `--json`.** Hook subcommands speak the hook protocol instead.
- **Files are written atomically** (`platform/fsio.py`): a temporary file in the same directory, then rename (retried for up to two seconds while Windows reports the target as in use). UTF-8, the line-ending style of an existing file is kept.
- **One write lock per blueprint** (`platform/locking.py`, D00119): an operating-system lock on a file in the system temporary folder named after the blueprint path, re-entrant inside a process, released by the OS when a process dies. The dispatcher holds it for every short changing command; long commands (`rules promote`, `implement`/`rebuild` `start`/`next`/`advance`, `presets install`, `arch metrics`, `golden`) take it only around their writes. ID allocation, index regeneration, run state, `status.json`, `inbox/status.json`, the logs and the edit log are always written under it. Parallel agents may call the CLI at the same time.
- **A command that changes blueprint files lists them**, appends a line to `.amber/.state/log.jsonl`, and refreshes `status.json`.
- **Project commands run without a shell** (`platform/procs.py`: executable search including `.cmd`/`.bat`, timeouts).

```
python -m sdd_amber <args>
   __main__  --- "hook" first arg? --yes--> hooks.dispatch.main   (no registry, fast)
      |no
   cli.run -> build_parser (discovers commands) -> Context(root, blueprint)
      -> command.run(ctx, args) -> Outcome -> print text or JSON, log, refresh status.json
```

## Subcommand registry (extension point)

`cli/registry.py` holds the registry. A command is a function `run(ctx, args) -> Outcome`:

```python
from sdd_amber.cli.registry import command, Outcome

def _configure(parser):
    parser.add_argument("--area")

@command("thing do", help="One line.", configure=_configure, changes=True)
def thing_do(ctx, args):
    return Outcome(text="done", data={"schema": ..., "schemaVersion": 1}, changed=["path/relative/to/root"])
```

How to add a command:

1. Put the module where the dispatcher finds it, with no other edit: `scripts/sdd_amber/cli/commands/<anything>.py`, or `scripts/sdd_amber/<package>/commands.py` for a module folder.
2. Name with one or two words (`"decision new"`); the first word becomes a group.
3. `blueprint=`: `"required"` (default; exit 2 without a blueprint), `"folder"` (a bare `.amber/` folder counts: `validate`, `init-blueprint`), `"optional"` (`ctx.root` may be `None`), `"none"`.
4. `changes=True` if it may change files; return the changed paths in `Outcome.changed`.
5. `raw=True` is for hook entries: the command prints its own protocol output and any exception ends with exit 0.
6. Add a schema in `templates/schemas/` for the `--json` document and a test.

Other extension points: `blueprint/index.py` `register_step(name, fn)` (generated files), `blueprint/validate.py` `register_check(fn)`, `migrate/steps.py` `register_step(version, fn)`, `machine/lastrun.write_last_run`.

The dispatcher guarantees: `--json` on every command, error documents, exit codes, change log, `status.json` refresh. Global options: `-C/--cwd <dir>` (where to start the blueprint search) and `--skill <name>` (recorded in the log).

## Exit codes

| Code | Meaning |
|---|---|
| 0 | pass |
| 1 | fail: checked and at least one problem (also validation errors, unknown references, invalid answers) |
| 2 | could not run: wrong arguments, no blueprint, no Python |
| 3 | unverified: nothing failed, but something could not be checked (no adapter, YAML unreadable) |
| 10, 11 | `inbox status` only: `needs-user`, `needs-resolve` |

A check that could not be performed is never reported as passed. Hooks follow their own rules (exit 0, or 1 for internal errors; never 2).

## JSON conventions

- Every document starts with `schema` (`sdd-amber/<name>`) and `schemaVersion`. Fields are only added within a version.
- camelCase keys, ISO 8601 timestamps with offset, paths relative to the blueprint root with forward slashes, `null` for "not known".
- Two-space indent, UTF-8, trailing newline, fixed key order (`machine/jsonio.py`). Committed documents (`audit/index.json`) contain no timestamps.
- References use one format everywhere: `rule:fees-7`, `decision:D00003`, `event:E00002`, `req:E00002.R1`, `question:Q7`, `comparison:A00001`, `golden:fees/case`, `file:<path>[#anchor|:line]` (`machine/refs.py`). `get <ref>` resolves any of them.

**Error documents.** With `--json` a failing command still prints:

```json
{ "schema": "sdd-amber/error", "schemaVersion": 1,
  "error": { "code": "unknown-rule", "message": "no rule fees-99", "ref": "rule:fees-99" } }
```

Codes in use include `no-blueprint`, `usage`, `unknown-ref`, `unknown-rule`, `unknown-decision`, `unknown-area`, `unknown-chunk`, `audit-requirements`, `audit-source`, `rebuild-config`, `import-empty`, `import-ambiguous`, `import-invalid`, `import-too-new`, `import-choice`, `import-project-not-empty`, `import-same-project`, `import-run-exists`, `import-old-code`. Without `--json` the message goes to stderr.

## Logs and state files

| File | Purpose |
|---|---|
| `.amber/.state/log.jsonl` | one line `{at, command, skill, changed, result}` per blueprint-changing command; rotated at 5 MB (`machine/log.py`) |
| `.amber/.state/last-run/<skill>.json` | written by `sdd-amber last-run` at the end of each skill (D00061) |
| `.amber/.state/fingerprints.json` | test hashes (D00066) |
| `.amber/.state/edits-<session>.json`, `lint-<session>.json`, `stop-progress.json` | hook state |
| `.amber/.state/progress-history.jsonl` | finished steps of earlier runs (estimate) |
| `.amber/.state/implement-state.json` | implement run (local) |
| `.amber/rebuild-state.json` | rebuild run (committed, so another clone can continue) |
| `.amber/status.json`, `.amber/progress.json`, `.amber/inbox/status.json` | generated views |

## Project commands

`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand` and `apiExportCommand` are used as soon as they are set (`COMMAND_KEYS` in `blueprint/config.py`). The settings file is trusted (D00138). The JSON fields `trusted`, `trust` and `trustRequired` remain for older callers and always report the confirmed state (api-77).

## Precise and coarse tests

`platform/testresults.py` evaluates `testCommand` in two modes.

| Mode | When | A rule passes when |
|---|---|---|
| **precise** | `testReport` is set (JUnit XML) | at least one test is tagged with it and all its tagged tests passed (no `failure`, `error`, `skipped`). A missing or stale report: nothing passed. |
| **coarse** | no `testReport` | the command exits 0 and at least one tag for the rule exists in the test files |

A test belongs to a rule when `testRuleTagPattern` matches its `name` (or `classname` + `name`). Rebuilds and the regression check of implement need precise mode. The test command has a 30 minute limit. The tag scan (text match) also finds rules without tests and tests with unknown rule IDs.

## Commands by group

**General**

| Command | Purpose |
|---|---|
| `preflight --skill <n>` | start check of every skill: interpreter, blueprint, format, inbox, runs, models |
| `init-blueprint [--repair]` | create `.amber/` from templates; never overwrites |
| `area add`, `layer add` | create folder with standard files, register, run `index` |
| `detect` | languages, test command, test paths, JUnit options, lint tools (runs nothing) |
| `validate` | blueprint errors and warnings |
| `index` | regenerate decision indexes, audit index, README generated block |
| `status [--write]` | overview, next action, `status.json` |
| `last-run --skill ... --result ...` | write `last-run/<skill>.json` |

**Machine interface:** `get <ref>`, `export`.

**Rules and decisions:** `decision new|show|renumber`, `rules promote <ids> | --area | --all-planned [--reviewed --evidence [<rule>=]<file>:<line>[-<line>]]`. A review rule needs a place; for a built rule the call renews its evidence.

**Inbox:** `inbox status|answer|add|number|take-requests|archive`.

**Audit:** `audit new|show|status|lines|coverage`. `audit/lines.py` keeps the line ledger of a wish (`.amber/.state/coverage/`) and reads the reviewer's verdicts (`.amber/.state/review/wish-<note>.json`); `inbox archive` refuses a wish with gaps (`--accept-gaps`). `audit/coverage.py` computes whether requirements are proven, for `audit coverage`, `status` and `changelog`. `audit/evidence.py` owns `audit/evidence.json`.

**Extract:** `inventory [--summary|--mark]`, `history-extract`.

**Presets, release, migration:** `presets list|install`, `changelog [--apply <v> [--accept-open <req,…>]]`, `migrate [--dry-run]`.

**Notifications:** `notify send|status|session`. The dispatcher calls `notify.publish.after_change` after every command, outside the write lock; it compares each document with `.amber/.state/notify.json`.

**Checks:** `progress [--verify]`, `fingerprint --store|--verify`, `api-diff`, `golden`, `lock-tests on|off`.

`api-diff` compares paths, methods, parameters, request bodies, response codes and schema properties (local `$ref`s resolved) between `behavior/api/openapi.json` and the output of `apiExportCommand`. Missing or changed items fail; extra items are warnings. Limits: no semantic comparison of descriptions, examples or security schemes; no remote references; YAML only if the `yaml` module happens to be importable, otherwise `unverified`.

**Architecture:** `arch new|metrics|score|record|status`.

**Runs:** `implement start|next|advance|status|pause|resume|abort`, `rebuild config|export|import|next|advance|status|pause|resume|clean`.

**Hooks:** `hook session-start|pre-tool|post-edit|stop` (see [hooks.md](hooks.md)).

## The run engine

Rebuild and implement share `runs/`. A **run** is a list of steps that the CLI moves through. The model never decides which step is next.

```mermaid
flowchart TD
  B["rebuild/steps.py, implement/steps.py<br/>build the step list"] --> N["next: engine.start_current<br/>prints agent, model, instruction file, attempt"]
  N --> A["agent does the step"] --> V["advance: gate(step)"]
  V -- "passed: engine.pass_current" --> N
  V -- "failed: engine.fail_current,<br/>failure text for the agent" --> N
  V -- "repair: engine.insert_before_current<br/>(rebuild verify only)" --> N
  V -- "stop: engine.block_current,<br/>engine.stop_blocked" --> X["run blocked"]
  X -- "resume: fresh attempt counter" --> N
```

**Module roles** (`runs/`): `engine.py` (step objects and transitions: `make_step`, `new_state`, `start_current`, `pass_current`, `fail_current`, `block_current`, `continue_after_block`, `stop_blocked`, `insert_before_current`, `skip_step`, `pause`, `resume`, `finish`, `marker`), `state.py` (load/save, schema check), `progress.py` (the `progress.json` document), `history.py`, `live.py` (read-only views for status, session-start, stop hook, guard), `phases.py` (fixed phase IDs), `clock.py` (replaceable in tests), `output.py` (the `run-step` document shared by both kinds).

**Step states:** `pending`, `running`, `done`, `failed` (a retry follows), `blocked`, `skipped`. A step counts `attempts` (started) and `failures` (failed gates); the attempt shown is `failures + 1`.

**Attempts and blocked.** After `rebuild.maxAttempts` (default 3) failed attempts a step is `blocked`. A blocked *green* step (rebuild) or a blocked area (implement) does not stop the run: its rules stay `planned`/unticked, the run continues with the next area. Any other blocked step stops the run with state `blocked`. `resume` restarts the blocked step with a fresh counter (D00080).

**Pause and resume.** `pause` sets state `paused`; `resume` continues. Time spent paused or blocked is subtracted from step durations (`pausedSeconds`) but counts in `elapsedSeconds`. The Stop hook pauses a run with "stopped without progress" when two consecutive blocks see the same marker.

**`progress.json`** is a view written at every state change of a run, validated against `progress.schema.json`. All 14 phase IDs are always present in fixed order (`setup`, `arch-variants`, `arch-judge`, `architecture`, `pause`, `skeleton`, `red`, `green`, `promote`, `refactor`, `verify`, `review`, `docs`, `done`); unused ones are `skipped`. `steps` is the complete list from the start (a repair step adds one, with `"repair": true`). `percent.steps` = finished ÷ all, `percent.rules` = done ÷ in scope. Above 2,000 rules the `rules` list is omitted (`rulesOmitted: true`; `status --json --rules` prints it). `stalled` is reported by `status` when a `running` run has not been updated for longest step + 15 minutes.

**Estimate.** Remaining steps × the median duration of finished steps of the same phase in this run; for a phase with none, the median from `progress-history.jsonl`; failing that, the median of all finished steps (D00081); without any basis `estimate` is `null`. `confidence`: `low` under 3 finished steps, `medium` 3-9, `high` 10 or more. It is an estimate, not a promise.

### Rebuild

Step list (created from `rebuild.md`; optional steps are always present and `skipped` when unused, D00078):

```mermaid
flowchart TD
  S["0 setup<br/>orchestrator"] --> V["1 variants<br/>amber-architect"]
  S -- "layers/tech kept, no trigger" --> A
  V --> J["1 judge-1, 1 judge-2<br/>amber-judge"]
  J -- "passes disagree" --> J3["1 judge-3<br/>amber-judge"] --> A
  J -- "passes agree" --> A["1 architecture<br/>amber-architect"]
  A -- "pause-after-architect" --> P["1 pause<br/>command line"] --> K
  A --> K["1 skeleton<br/>amber-implementer"]
  K --> R["2 red<br/>amber-test-writer"] --> G["3 green<br/>amber-implementer"]
  G -- "next area" --> R
  G --> F["4 refactor<br/>amber-implementer"] --> VE["5 verify<br/>amber-verifier"]
  VE -- "result failed" --> RP["5 repair<br/>amber-implementer"] --> VE
  VE -- "review-at-end: no" --> D
  VE --> RV["6 review n<br/>amber-reviewer"]
  RV -- "new findings, rounds left" --> FX["6 fix n<br/>amber-implementer"] --> RV
  RV --> D["7 docs<br/>amber-implementer"] --> DN["done<br/>command line"]
```

`judge-3` is skipped at run time when the two passes agree. `1 pause` and `done` are carried out by `next` itself.

**Gates** (`rebuild/gates.py`; deterministic, never a model):

| Step | Gate |
|---|---|
| `0 setup` | `validate` passes; `rebuild.md` complete; progress list generated; guard canary absent (otherwise `stop`) |
| `1 variants`, `1 judge-n` | `arch metrics` / `arch score` accept the files; a blocked comparison stops the run |
| `1 architecture` | `layers/tech/spec.md` has a non-removed rule; `areaPaths`, `testPaths`, `testCommand`, `testReport` (JUnit), lint and golden/API settings present; `validate` passes |
| `1 skeleton` | `testCommand` produces a parseable JUnit report (exit code ignored); then hashes of `rebuild.protectedPaths` and the test keys of `amber.json` are stored |
| `2 red` | every non-removed `Verify: test` rule and fixed requirement of the area has a tagged test; after the run **no** tagged test of the area passes (red proof); no earlier passing test fails. Then the area's test files are fingerprinted and appended to `.lock-tests` |
| `3 green` | all tagged tests of the area pass; no regression (tracked per rule, D00081); locked test fingerprints and protected hashes unchanged. The CLI ticks the rules in `rebuild-progress.md` and restores their original status and `Since` (`rebuild/restore.py`) |
| `4 refactor` | ticked tests still pass; fingerprints and protected hashes unchanged; `lintCheckCommand` succeeds if set |
| `5 verify` | verdict file from `amber-verifier` complete; all hard checks (`progress --verify`, `fingerprint --verify`, protected hashes, `api-diff`, `golden`, fixed requirements, review verdicts, test doubts, blocked areas, inbox override). Result `passed`, `passed-with-unverified` or `failed` in the first line of `inbox/rebuild-report-<date>.md`. `failed` inserts `5 repair` (D00079) |
| `6 review` | a valid findings file `.amber/.state/review/<run>/round-<n>.json` exists; after the last attempt the review is skipped (`implement/review.py`, shared with `implement`) |
| `6 fix <n>` | like `4 refactor`, then all hard checks of `5 verify` with the recorded verdicts |
| `7 docs` | `README.md` and the assumptions file exist; tests green; fingerprints unchanged |
| `done` | creates the `rebuild` audit event, state `done`, removes `.lock-tests` |

Fingerprints live in local state, but a rebuild mirrors them into the committed `rebuild-state.json` (key `fingerprints`, D00076) so another clone can verify earlier areas. `rebuild import` writes a seed state without a `state` key that remembers `originalStatus` (D00077); `rebuild next` creates the run from it. Build order is data first, then overview order, `api` and `integrations` last (known approximation).

The orchestrator loop (`skills/rebuild/SKILL.md`): `rebuild resume` once, then `rebuild next --json` → read the step's file in `skills/rebuild/phases/` → start the agent → `rebuild advance` → repeat until the state is `done`, `paused` or `blocked`.

### Implement

```mermaid
flowchart TD
  S["0 setup<br/>implement start"] --> R["2 red<br/>amber-test-writer"] --> G["3 green<br/>amber-implementer"] --> P["4 promote<br/>command line"]
  P -- "next area" --> R
  P -- "preset setup pending" --> T["tools<br/>amber-implementer"] --> D
  P --> D["5 docs<br/>amber-implementer"]
  D -- "reviewRounds: 0" --> X
  D --> V["6 review n<br/>amber-reviewer"]
  V -- "new findings, rounds left" --> F["7 fix n<br/>amber-implementer"] --> V
  V --> X["done<br/>command line"]
```

`implement start [--area A] [--feature E] [rule-ids]` collects every failed precondition and reports them together; nothing is written before all pass:

- `validate` passes; no rebuild in progress; a test command exists or is chosen by `implement start` from the project files or `layers/tech` and stored (D00107);
- no unanswered question *concerns* a rule in scope;
- every rule in scope belongs to a *ready* feature event: `Source: prompt`, or a `Readiness` section without a failed point (D00083, D00106): a point fails only when a line (or the value after its label) starts with `not ready`, `not passed` or `failed`, or has an unticked `[ ]`; the same words inside a sentence do not count. Without explicit selection not-ready rules are left out and reported; an explicit selection with a not-ready rule fails the start.

| Step | Gate |
|---|---|
| `red` | every rule in scope has a tagged test; none passes; no regression against the baseline taken at start (precise mode only; coarse mode skips the check, D00085). Then the test files are locked (the run's own lines in `.lock-tests`, hashes in the state, D00084) |
| `green` | all tagged tests of the rules in scope pass; no regression; locked files unchanged |
| `promote` | carried out by `next`: `rules promote` for the area's rules; only green rules become `implemented` |
| `docs` | tests still green |
| `review` | valid findings file; a verdict for every rule in `inputs.verdictRules`; `met` names existing lines, `not-met` has a finding. Later rounds ask only for rules that were not met or that a finding names |
| `strength` | only with `implement.testStrength.enabled`; carried out by `next` (`implement/strength.py`): changes lines in a temporary copy and runs the tests |
| `strengthen` | tests still green, locked tests unchanged; then one more `strength` for the weak rules. A failure skips it |
| `done` / `abort` | remove exactly the lock lines this run added |

Assumptions are `inbox/implement-assumption-<date>.md` files that appeared during the run (D00086); at the end the CLI folds them into `Origin: ai` decision records and archives them (D00113, `fold_assumptions`). The skill loop: `implement start [args]`, then `next` → agent → `advance` until the state is not `running`; a paused or blocked run resumes with `start` and no arguments.

## Architecture comparison

`arch/` drives a comparison with a small state machine in `layers/tech/comparisons/A<nnnnn>/state.json` (D00072):

```mermaid
flowchart LR
  D["design"] -- "arch metrics" --> J["judge"]
  D -- "K1 fails for all: repair once" --> D
  D -- "still failing" --> B["blocked"]
  D -- "one viable variant" --> R
  J -- "passes disagree: third pass" --> J
  J -- "a pass rejected twice" --> B
  J -- "arch score" --> R["record"] -- "arch record" --> N["done"]
```

Every command prints a `next` action so the skill is driven by state alone.

**Metrics** (`arch/metrics.py`, `metrics.json`): counts of components, interfaces, dependencies; fan-in and fan-out; new components and interfaces; cycles; layer violations (dependency pointing upward); touched components per scenario and the average; components per rule. **Knock-out K1:** a variant leaving a non-removed rule in scope without a component is excluded; if all fail, one repair attempt, then `blocked`. Judges may report a violated `Origin: user` constraint as a knock-out in the score file (D00074).

**Anchors** (D00069) give the score a judge is expected to follow; a score more than one point away is rejected:

| Criterion | Rule |
|---|---|
| K5 dependency structure | a cycle or three or more layer violations → 1; one or two → 3; none → 5 |
| K6 change effort (average touched components) | ≤1 → 5, ≤1.5 → 4, ≤3 → 3, ≤4 → 2, more → 1 |
| K8 build effort (new components + new interfaces) | ≤2 → 5, ≤4 → 4, ≤7 → 3, ≤10 → 2, more → 1 |

**Score validation** (`arch/scoring.py`, D00070): schema; expected order; every backticked token in the evidence must be a component, interface, external dependency or layer of that variant (or a rule, decision, scenario or criterion ID); every PascalCase name that belongs to *another* variant is an error; the evidence must cite at least one name. A rejected file is re-run once.

**Decision:** per pass weighted score = Σ(weight × score) ÷ Σ(weights); final = average of the passes. Passes **agree** when they have the same winner; otherwise pass 3 (model `architect`, order b, c, a) runs and all three are averaged. **Ties:** every variant within `architecture.tieMargin` of the best is a candidate (D00071). Preference order: no cycles and no layer violations, lower build effort, lower average scenario count, then variant `a`. The pass winners use the same chain.

**Record** (`arch record`): writes `result.md`, the decision record (`Origin: ai`, or `user` when the user's stated preference matches the winner), supersede links taken from the winning variant (D00073), and the `architecture` audit event. The event is required only once the comparison is recorded (D00075).
