# Starting skills without a person

Skills use a model: `init`, `presets`, `extract`, `resolve`, `implement`, `review`, `release`, `migrate`, `architect`, `rebuild-export`, `rebuild-import`, `rebuild`, `status`. An external system starts one with Claude Code in non-interactive mode and reads the outcome from a file. Whatever can be done with the CLI alone ([cli.md](cli.md)) should be — a skill costs time and money.

## The invocation (verified)

```sh
cd /work/club-manager
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 \
claude -p "/sdd-amber:resolve" --output-format json \
  --permission-mode dontAsk \
  --allowedTools "Bash(sdd-amber *),Edit,Write,Read,Glob,Grep,Agent"
```

- Run it **in the project directory** (the one with `.amber/`). The plugin must be installed for that project; for a plugin that is not installed add `--plugin-dir <path to the plugin>`.
- The prompt starts with the skill: `/sdd-amber:<skill> [arguments]`. Only the first skill of a prompt is loaded; the rest of the line is its argument. Arguments are the same as in an interactive session (an area name, `--no-history`, `--answers <file>`, …).
- `--output-format json` makes `claude` print one JSON object when the run ends: `type`, `subtype` (`success`), `is_error`, `result` (the final text), `session_id`, `total_cost_usd`, `num_turns`, `terminal_reason`, `permission_denials`. **Check `is_error` first** (and the exit code of `claude`); `result` is prose for people. Newer Claude Code versions also add `earlier_results[]` with the text of earlier turns.
- **Never use `--bare`**: it skips the plugin's hooks, so the guard that protects tests, specs and the inbox would not run.
- **Long runs:** `claude -p` waits for background subagents only until a 10-minute idle ceiling, then exits with code 0 and a warning on standard error — the run may then be unfinished. Set `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` (no ceiling) for `resolve`, `extract`, `implement` and `rebuild`, and add your own timeout around the process.
- Cost control: `--max-budget-usd <amount>` and `--max-turns <n>` stop a run that costs more than you allow; the skill then ends `partial` or `stopped` and can be started again (runs resume where they stopped).

This invocation was verified with Claude Code 2.1.353 (see the plugin's `docs/developer/architecture.md`, fact V8). The integration scripts in [examples/](../../examples/integration/) are tested against the CLI only; they never start `claude` in the tests.

## Reading the result

The text in `result` is not the interface. When a skill ends it writes `.amber/.state/last-run/<skill>.json` ([last-run.md](files/last-run.md)):

```json
{
  "schema": "sdd-amber/last-run",
  "schemaVersion": 1,
  "skill": "resolve",
  "startedAt": "2026-12-21T20:24:11+01:00",
  "endedAt": "2026-12-21T20:31:40+01:00",
  "result": "ok",
  "summary": "2 questions applied, E00003 created, 3 rules added.",
  "changed": ["event:E00003", "rule:fees-9"],
  "questionsAsked": [],
  "nextAction": { "who": "user", "what": "run-implement", "command": "/sdd-amber:implement", "ref": "file:.amber/audit/index.json", "hint": "Features with planned rules exist: run /sdd-amber:implement." }
}
```

| `result` | Meaning | What a program does |
|---|---|---|
| `ok` | the skill did what was asked | read `nextAction` and continue |
| `partial` | part was done (cost limit, some chunks failed) | read `summary`; run the skill again if `nextAction` still names it |
| `blocked` | something prevents the skill (open run, failed gate, refused permission) | read `summary`; a person must act |
| `stopped` | the skill stopped on purpose (needs a person, `confirm: false`) | read `nextAction`, see below |

Compare `endedAt` with the time you started the run — a file from an earlier run looks the same. After the run `sdd-amber status --json` (or `.amber/status.json`) holds the new `nextAction` and `lastRuns`.

## When a skill needs a person

A skill never waits for an answer in a headless run: the question tool is not available (it is denied in `dontAsk` mode and does not exist for subagents). Instead it

1. takes the value from the `--answers` file when there is one,
2. otherwise uses the documented default and lists the defaults it used in its summary,
3. otherwise stops: `result` is `stopped` or `blocked`, the open questions are in `.amber/inbox/questions.md`, and `nextAction` says `answer-questions` (or what else is needed).

A program then shows the questions to a person ([recipes.md](recipes.md), recipe 3), writes the answers with `sdd-amber inbox answer` and starts `resolve` again. A refused permission to run `sdd-amber` is an operator error: the skill says so and stops (fix the permissions below).

## `--answers <file>`: skills that ask

Six skills ask questions. Give each the answers as a JSON file and pass it as an argument: `claude -p "/sdd-amber:init --answers /work/answers-init.json" …` (use an absolute path). Each file starts with `schema` and `schemaVersion` and has a JSON Schema in `templates/schemas/answers-<skill>.schema.json`. Missing keys get the default named below, and the skill lists them in its summary. The other skills (`implement`, `rebuild`, `rebuild-export`, `review`, `status`, `migrate`, `architect`) do not ask; `rebuild` pauses as a state instead (see `resume-run`).

### `init` — no answers needed

`init` asks nothing since D00108, so it needs no answers file; the schema `answers-init` remains only for old callers and is ignored by the skill.

#### Old format `answers-init`

```json
{
  "schema": "sdd-amber/answers-init",
  "schemaVersion": 1,
  "description": "A small club manager: members, yearly fees and events, used by the club treasurer on the command line.",
  "areas": [
    { "name": "members", "description": "Who belongs to the club.", "keywords": ["member", "family", "address"] },
    { "name": "fees", "description": "What members pay and when.", "keywords": ["fee", "discount", "bank export"] },
    { "name": "events", "description": "Club events and their participants.", "keywords": ["event", "waiting list"] }
  ],
  "testCommand": ["python", "tests/run.py"],
  "testPaths": ["tests/**"],
  "testReport": { "format": "junit", "path": "tests/reports/junit.xml" },
  "areaPaths": { "members": ["src/members/**"], "fees": ["src/fees/**"], "events": ["src/events/**"] },
  "trustCommands": true,
  "addMissing": false
}
```

Defaults: `description` — the skill argument, else derived from the README, else the folder name; `areas` — none created; `testCommand`, `testPaths`, `testReport`, `areaPaths` — only values detected with high confidence are stored; `trustCommands` — `false` (run `sdd-amber trust` yourself after reading the commands); `addMissing` (blueprint already exists) — `false`.

### `presets` — `answers-presets`

```json
{
  "schema": "sdd-amber/answers-presets",
  "schemaVersion": 1,
  "presets": ["docs-split", "linting"],
  "confirmSetup": false,
  "trustCommands": false
}
```

Defaults: `presets` — those named in the skill arguments; `confirmSetup` — `false` (rules and settings are installed, setup commands stay planned and are printed); `trustCommands` — `false`.

### `extract` — `answers-extract`

```json
{
  "schema": "sdd-amber/answers-extract",
  "schemaVersion": 1,
  "useHistory": false,
  "areas": ["members", "fees", "events"],
  "confirmCost": true
}
```

Defaults: `useHistory` — `false` (the session history of the project is not read); `areas` — the proposed areas that already exist; `confirmCost` — `false`: with more than 20 chunks the skill stops at the cost notice and says so in its summary. Set `true` only after the cost is acceptable.

### `resolve` — `answers-resolve`

The same format as in [recipes.md](recipes.md), recipe 3; `resolve` writes the answers with `inbox answer` and then applies them:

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

Each answer has `question` and exactly one of `keys` (option keys; several for multi-select), `none`, `text`, `other`, `skip` or `drop`. Questions without an answer stay open. An invalid answer (unknown key, wrong kind) is reported and not guessed. Since answers can also be written before with `sdd-amber inbox answer`, an `--answers` file is optional for `resolve`.

### `release` — `answers-release`

```json
{
  "schema": "sdd-amber/answers-release",
  "schemaVersion": 1,
  "version": "1.3.0",
  "fixed": [],
  "bumpProjectFiles": false,
  "confirm": true
}
```

Defaults: `version` — the proposal of `sdd-amber changelog`; `fixed` — (for a patch release) the list of what was fixed; `bumpProjectFiles` — `false`; `confirm` — with `false` the skill writes nothing and only prints the proposal. The skill never creates the git tag.

### `rebuild-import` — `answers-rebuild-import`

```json
{
  "schema": "sdd-amber/answers-rebuild-import",
  "schemaVersion": 1,
  "change": { "language": "Node.js with TypeScript", "framework": null },
  "replace": false,
  "models": { "architect": "opus", "implement": "sonnet" },
  "oldCode": "none",
  "buildOrder": ["data", "members", "fees", "events", "api", "integrations"],
  "pauseAfterArchitect": false,
  "reviewAtEnd": true
}
```

Every key is optional. `change` maps an aspect `id` (from `sdd-amber rebuild import --check --json`, for example `language`, `framework`, `tech`, `design`) to a wish, or to `null` when the architect decides; without it everything stays as it was. Defaults: `models` — those of the exported `amber.json`; `oldCode` — `none` (`reference-only` works only when the old project can be reached from here); `buildOrder` — the proposal in the export; `pauseAfterArchitect` — yes when technology changes; `reviewAtEnd` — yes; `replace` — `false`: a project with rules of its own is not touched. The same file works without a model: `sdd-amber rebuild import --answers <file>` ([recipes.md](recipes.md), recipe 6).

## Permissions for unattended runs

`claude -p` has nobody to answer a permission prompt, and a run that stops at a prompt looks like a hang. Decide the permissions up front:

| Option | Effect |
|---|---|
| `--permission-mode dontAsk` | everything not allowed is denied at once (no prompts, no hang); the question tool is denied too — that is why asking skills read `--answers` |
| `--allowedTools "Bash(sdd-amber *),Edit,Write,Read,Glob,Grep,Agent"` | allows the plugin's CLI, file work and the tool that starts subagents. Quote the list; the space before `*` matters |
| project test commands | `implement` and `rebuild` run tests: add the test runner, e.g. `Bash(python *)` or `Bash(npm test)` |
| `--permission-mode acceptEdits` | file edits are accepted without a rule; commands still need allow rules |
| `--permission-mode bypassPermissions` | no checks at all — only in a disposable container; the plugin's guard hook still applies, but it is not a sandbox |

The same rules can be put once into the project's `.claude/settings.json` (`permissions.allow`) instead of the command line. Without the allow rule for `sdd-amber`, every skill stops with a message that says exactly that. Run it in the project directory: the skills never change anything outside the project root, and the plugin's guard hook refuses writes to files a skill may not touch (for example tests during `implement`, or specs outside `resolve`).

## Which skill for which `nextAction`

| `nextAction.what` | Headless command |
|---|---|
| `run-resolve` | `claude -p "/sdd-amber:resolve"` (add `--answers <file>` if questions will come up) |
| `run-implement` | `claude -p "/sdd-amber:implement"` — consider limiting the scope: `/sdd-amber:implement --area fees` |
| `resume-run` | `claude -p "/sdd-amber:implement"` or `"/sdd-amber:rebuild"` (in the rebuild target) — the skill resumes the paused run |
| `run-rebuild` | `claude -p "/sdd-amber:rebuild"` in the new project — a rebuild is prepared and not started yet |
| `run-migrate` | a person looks first: the automatic migration was not possible. `claude -p "/sdd-amber:migrate"` shows why |
| anything else | a person acts; there is no headless command |

A complete loop is [examples/poll-next-action.sh](../../examples/integration/poll-next-action.sh) ([.py](../../examples/integration/poll-next-action.py)).
