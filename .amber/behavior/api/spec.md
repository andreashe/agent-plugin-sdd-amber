# Api

<!-- amber:area id=api -->

## Purpose
Everything the plugin offers to callers: the `sdd-amber` command-line program (commands, flags, exit codes, JSON output, error documents), the machine interface for other systems (generated JSON files, references, schemas, headless skills), and the input and output contract of the hooks. Mapping: `validate`, `index`, `decision`, `audit new`, `area add` and `layer add` are described in `data`; the commands of a skill are described in that skill's area; this area describes `preflight`, `trust`, `rules promote`, `get`, `export`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `progress` and the general rules for all commands.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| api-1 | All plugin functions are subcommands of one program named `sdd-amber`. | implemented | 0.1.0 | test | D00014 |
| api-2 | Every subcommand prints human-readable output by default and offers `--json` for machine-readable output; hook subcommands speak the hook protocol instead. | implemented | 0.1.0 | test | — |
| api-3 | ~~No subcommand uses the network or performs a git write operation.~~ | removed | 0.1.0 | test | D00132 |
| api-4 | Files are written atomically, as UTF-8, keeping the line-ending style of an existing file. | implemented | 0.1.0 | test | — |
| api-5 | A subcommand that changes blueprint files prints the list of changed files. | implemented | 0.1.0 | test | — |
| api-6 | Every subcommand that changes the blueprint appends one line to the local change log with the time, command, skill, changed references and result. | implemented | 0.1.0 | test | — |
| api-7 | The change log is rotated at 5 MB and the old part receives a numeric suffix. | implemented | 0.1.0 | test | — |
| api-8 | A check ends with pass (exit code 0), fail (exit code 1, also for validation errors) or unverified (exit code 3). | implemented | 0.1.0 | test | D00029 |
| api-9 | A check that could not be performed (no adapter configured, YAML not readable) is reported as unverified and never as passed. | implemented | 0.1.0 | test | D00029 |
| api-10 | Exit code 2 means the command could not run at all: wrong arguments, no blueprint or no Python version. | implemented | 0.1.0 | test | — |
| api-11 | The inbox status command additionally uses the exit codes 10 and 11. | implemented | 0.1.0 | test | — |
| api-12 | With `--json`, a failing command still prints a document with the schema `sdd-amber/error`, schema version 1 and an error with code, message and reference. | implemented | 0.1.0 | test | — |
| api-13 | ~~The `preflight` command reports whether a Python interpreter and a blueprint were found, the blueprint root, the format check (ok, needs-migrate, too-new), whether the reference block with the rulebook import is present, the command trust state, the number of open inbox items and answered and unanswered questions, whether a rebuild is in progress and its step, and the models configured.~~ | removed | 0.1.0 | test | D00138 |
| api-14 | Without a blueprint every skill except `init` stops and points to `/sdd-amber:init`. | implemented | 0.1.0 | test | — |
| api-15 | When the rulebook import is missing a skill reads `.amber/README.md` itself first; when it is present the rulebook is not read again. | implemented | 0.1.0 | test | — |
| api-16 | Every skill ends by writing its result (skill, start, end, result, summary, changed references, questions asked, next action) to the skill's last-run file. | implemented | 0.1.0 | test | — |
| api-17 | A skill that asks questions accepts its answers as a JSON file through `--answers <path>`. | implemented | 0.1.0 | test | — |
| api-18 | ~~The five project commands (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) are executed only when the SHA-256 hash of their canonical JSON equals the hash stored in `.amber/.state/trust.json`.~~ | removed | 0.1.0 | test | D00134 |
| api-19 | ~~The trust command prints the project commands and stores their hash; with `--check` it only reports.~~ | removed | 0.1.0 | test | D00138 |
| api-20 | ~~When the hashes differ, hooks skip the commands silently, skills stop and explain, and the session line says so.~~ | removed | 0.1.0 | test | D00138 |
| api-21 | The test command runs with the project root as working directory, without a shell, with a time limit of 30 minutes. | implemented | 0.1.0 | test | — |
| api-22 | In precise mode the program runs the test command and reads the JUnit report; a test belongs to a rule when the tag pattern matches its name, also tried against class name plus name. | implemented | 0.1.0 | test | D00017 |
| api-23 | A test counts as passed only when it has no failure, error or skipped element, and a rule passes when at least one test is tagged with it and all its tagged tests passed. | implemented | 0.1.0 | test | — |
| api-24 | When the report is missing or older than the start of the run, every test counts as not passed. | implemented | 0.1.0 | test | — |
| api-25 | In coarse mode, the program scans the test files for rule tags and runs the test command; when it exits with 0, every rule with at least one tag passes, otherwise no rule passes. | implemented | 0.1.0 | test | D00017 |
| api-26 | The tag scan is also used to find rules without tests and tests with unknown rule IDs. | implemented | 0.1.0 | test | — |
| api-27 | The promote command runs the tests and sets every given planned rule that passes to implemented with `Since: unreleased`. | implemented | 0.1.0 | test | — |
| api-28 | A rule that does not pass stays planned and is listed with the reason (no tagged test or a failing test). | implemented | 0.1.0 | test | — |
| api-29 | ~~A rule verified by review is promoted only when the option `--reviewed` is given.~~ | removed | 0.1.0 | test | D00139 |
| api-30 | The promote command accepts rule IDs, a whole area or all planned rules. | implemented | 0.1.0 | test | — |
| api-31 | The fingerprint command stores hashes of test files and protected files per area and verifies them, reporting changed, deleted and, for locked globs, added files. | implemented | 0.1.0 | test | — |
| api-32 | The progress command ticks a rule's checkbox only when all tests tagged with the rule pass, and its verify option fails when any test item is unticked. | implemented | 0.1.0 | test | — |
| api-33 | The API comparison compares paths, methods, parameters (name, location, required), request body, response status codes and the schemas' property names, types and required lists after resolving local references. | implemented | 0.2.0 | test | — |
| api-34 | In the API comparison, missing or changed elements are failures, and additional paths, methods or optional properties are warnings. | implemented | 0.2.0 | test | — |
| api-35 | The API comparison is unverified when no export command is configured, when no contract exists although `api` has rules mentioning REST, or when a YAML file cannot be read. | implemented | 0.2.0 | test | — |
| api-36 | The golden command runs every golden case through the configured adapter and compares the output with the expected file using the case's compare mode; a case whose adapter exits non-zero fails, and without an adapter all cases are unverified. | implemented | 0.1.0 | test | — |
| api-37 | The lock command creates an empty test lock to protect all tests and removes it again; removing is refused during a rebuild. | implemented | 0.1.0 | test | — |
| api-38 | Every JSON document the plugin writes or prints starts with `schema` (`sdd-amber/<name>`) and `schemaVersion`, and within a schema version fields are only added, never removed or renamed. | implemented | 0.1.0 | test | D00039 |
| api-39 | Every JSON document and every JSON output has a JSON Schema shipped with the plugin, and the output validates against it. | implemented | 0.1.0 | test | — |
| api-40 | JSON uses camelCase keys, ISO 8601 timestamps with offset, paths relative to the blueprint root with forward slashes, `null` for unknown, UTF-8, two-space indentation and a fixed key order. | implemented | 0.1.0 | test | — |
| api-41 | Committed documents such as the audit index contain no timestamps, so they change only when their content changes. | implemented | 0.1.0 | test | — |
| api-42 | The project status file holds the plugin version, the blueprint's root, format version, project version and validity, the next action, the inbox state, the rule counts, the feature counts, the runs and the last runs, only as counts, states and references to detail files. | implemented | 0.1.0 | test | D00039 |
| api-43 | ~~The next action of the project status is one of none, answer-questions, run-resolve, run-implement, resume-run, fix-blocked, run-migrate, update-plugin, trust-commands or fix-validation.~~ | removed | 0.1.0 | test | D00121 |
| api-44 | Every entry is referenced by one string format: `area:`, `layer:`, `rule:`, `rationale:`, `decision:`, `event:`, `req:`, `question:`, `comparison:`, `finding:`, `golden:` and `file:` followed by the ID, and a reference object carries `ref` and, where known, `path`, `line` and `anchor`. | implemented | 0.1.0 | test | D00039 |
| api-45 | The command `get <ref>` resolves any reference and prints its reference, path, line, anchor, kind and parsed data, and exits with 1 for an unknown reference. | implemented | 0.1.0 | test | — |
| api-46 | The export command prints the whole blueprint as one JSON document with all entries and all reference links in both directions. | implemented | 0.1.0 | test | — |
| api-47 | Rules, decisions and events are never written from outside directly. | implemented | 0.1.0 | test | — |
| api-48 | The run state files have the fixed keys schema, schemaVersion, kind, state (running, paused, blocked, done, aborted), reason, step, area, attempt, startedAt, updatedAt, scope, progress, blocked and assumptions. | implemented | 0.1.0 | test | — |
| api-49 | The progress document has the sections run, current, percent, counts, phases, steps, rules and estimate, with the states pending, running, done, failed, blocked and skipped for phases, areas and steps, and planned, red, done and blocked for rules. | implemented | 0.2.0 | test | — |
| api-50 | A hook reads the JSON on standard input with at least `session_id`, `cwd` and `hook_event_name`, plus `tool_name` and `tool_input` for tool events, `stop_hook_active` and `last_assistant_message` for the stop event, and `agent_id` and `agent_type` inside subagents. | implemented | 0.2.0 | test | D00020 |
| api-51 | A hook ends with exit code 0 and at most one JSON object on standard output, except the session-start hook, whose standard output is plain text. | implemented | 0.2.0 | test | — |
| api-52 | A file path in a hook input is absolute and may use backslashes on Windows. | implemented | 0.1.0 | test | — |
| api-53 | The reference integration's request has the schema `sdd-amber/agentcore-request` with the fields action, args, answers, model and project, and its response has the schema `sdd-amber/agentcore-response` with action, ok, result, status, progress, workspace and error. | implemented | 0.1.0 | test | D00131 |
| api-54 | Every response of the reference integration contains the project's status, so the caller always learns the next action. | implemented | 0.2.0 | test | — |
| api-55 | The reference integration offers deterministic actions through the command line with `--json`, never through a shell string, and skill actions through the Agent SDK with the prompt `/sdd-amber:<skill> <args>` and `--answers`. | implemented | 0.2.0 | test | — |
| api-56 | The reference integration does not offer `init` and `presets` as actions. | implemented | 0.2.0 | test | — |
| api-57 | A long-running skill action of the reference integration returns at once with `accepted` and the run, and a second skill action while a run is busy is refused with an error document. | implemented | 0.2.0 | test | — |
| api-58 | The reference integration pushes results only when explicitly switched on, to a branch named after the run and never to the default branch. | implemented | 0.2.0 | test | — |
| api-59 | Texts from `answers` and `submit` are passed only as file contents or arguments, never interpolated into a shell or a prompt. | implemented | 0.2.0 | test | — |
| api-60 | `progress.json` has the schema `sdd-amber/progress` and fixed phase IDs, and it is the same structure for `implement` and rebuild runs. | implemented | 0.1.0 | test | D00040 |
| api-61 | The estimate has the fields remainingSeconds, finishAt, method, basis and confidence. | implemented | 0.2.0 | test | — |
| api-62 | The status commands of runs print the same information live as JSON, including the stalled flag, and can print the complete rule list. | implemented | 0.1.0 | test | — |
| api-63 | The command `last-run` writes a skill's result file after validating it, takes the next action from the project status, refreshes the project status file and refuses invalid input with exit code 2 without writing. | implemented | 0.1.0 | test | D00061 |
| api-64 | Every command that exits with a non-zero code appends a line with time, command, arguments, exit code and the first message line to `.amber/.state/errors.jsonl`. | implemented | 0.1.0 | test | D00115 |
| api-65 | The option `--exit-zero` of `inbox status` makes the command exit 0 whenever it ran, whatever the inbox state is. | implemented | 0.1.0 | test | D00115 |
| api-66 | `last-run` takes a plain path as a file reference and a plain ID as the reference of its kind. | implemented | 0.1.0 | test | — |
| api-67 | The result of the `preflight` command names a migration it carried out: from and to version, whether the rulebook was replaced, and the backup path. | implemented | 0.1.0 | test | D00123 |
| api-68 | When a rebuild is prepared but not started and the inbox needs nothing, the next action of the project status is starting the rebuild. | implemented | 0.1.0 | test | — |
| api-69 | ~~The next action of the project status is one of none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, trust-commands or fix-validation.~~ | removed | 0.1.0 | test | D00138 |
| api-70 | No subcommand performs a git write operation, and only the delivery of notifications uses the network. | implemented | 0.2.0 | test | D00132 |
| api-71 | ~~The five project commands (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) are executed only when the SHA-256 hash of their canonical JSON, together with the switched-on notification targets when there are any, equals the hash stored in `.amber/.state/trust.json`.~~ | removed | 0.2.0 | test | D00138 |
| api-72 | The reference integration records the runtime session it is called with before it does anything else in the project, and its client can end that session. | implemented | 0.2.0 | test | D00132 |
| api-73 | The reference integration offers the questions of `request.json` and accepts answers and wishes for them: it writes them into the file first and then runs the take-over. | implemented | 0.2.0 | test | D00135 |
| api-75 | The `preflight` command reports whether a Python interpreter and a blueprint were found, the blueprint root, the format check (ok, needs-migrate, too-new), whether the reference block with the rulebook import is present, the number of open inbox items and answered and unanswered questions, whether a rebuild is in progress and its step, and the models configured. | implemented | 0.2.0 | test | D00138 |
| api-76 | The next action of the project status is one of none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin or fix-validation. | implemented | 0.2.0 | test | D00138 |
| api-74 | The five project commands (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) are used as soon as they are set in `amber.json`; there is no confirmation step and no command for one. | implemented | 0.2.0 | test | D00138 |
| api-77 | JSON fields that reported the former confirmation stay in their documents within the schema version and always report the confirmed state; a former answer about it is accepted and ignored. | implemented | 0.2.0 | test | D00138 |
| api-78 | `audit coverage` lists for every requirement of the features in the next release whether it is proven and otherwise why not; with `--all` for all features, with `--run-tests` including failing tests. It exits with 0 when everything is proven and with 1 otherwise. | implemented | 0.2.0 | test | D00139 |
| api-79 | A requirement is proven when each of its rules is built and, for a rule verified by test, has a tagged test, or, for a rule verified by review, has a current place named as evidence, and when no reviewer verdict or strength check speaks against it. | implemented | 0.2.0 | test | D00139 |
| api-80 | `audit lines <inbox file>` lists every content line of a wish with its requirements, reason and verdict, by number and without the text; `--settle` records the reason for lines that need no requirement. | implemented | 0.2.0 | test | D00139 |
| api-81 | A rule verified by review is promoted only with the option `--reviewed` and at least one existing place given with `--evidence`; for a rule that is built already the same call renews its evidence. | implemented | 0.2.0 | test | D00139 |
| api-82 | The `preflight` command names the wishes and the answered questions that wait for `resolve` and reports whether `resolve` has to run before a build. | implemented | 0.3.0 | test | D00153 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| api-F1 | The program is `sdd-amber` and is started as the bare command by skills. | implemented | 0.2.0 | test | build-instructions-v2.md section 4.3 and 4.4 |
| api-F2 | The exit codes are 0 (pass), 1 (fail), 3 (unverified) and 2 (the command could not run), and the inbox status command uses 0, 10, 11 and 2. | implemented | 0.1.0 | test | build-instructions-v2.md section 8.3 and 8.4 |
| api-F3 | A failing command with `--json` prints `{ "schema": "sdd-amber/error", "schemaVersion": 1, "error": { "code", "message", "ref" } }`. | implemented | 0.1.0 | test | build-instructions-v2.md section 8.6 |
| api-F4 | ~~The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `trust`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|scaffold\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`.~~ | removed | 0.1.0 | test | build-instructions-v2.md section 8.4 |
| api-F5 | ~~Project commands are argument lists and run only when trusted.~~ | removed | 0.1.0 | test | build-instructions-v2.md section 3.11 |
| api-F6 | Test results come from a JUnit XML report (precise) or the exit code (coarse), and a rebuild always uses the precise mode. | implemented | 0.2.0 | test | build-instructions-v2.md section 8.2 |
| api-F7 | The ID patterns of references are fixed: areas and layers `[a-z][a-z0-9]*(-[a-z0-9]+)*`, decisions `D\d{5,}`, events `E\d{5,}`, requirements `E\d{5,}\.R\d+`, questions `Q\d+`, comparisons `A\d{5,}`. | implemented | 0.1.0 | test | build-instructions-v2.md section 8.6 |
| api-F8 | Build runs publish their progress in `.amber/progress.json`. | implemented | 0.2.0 | test | build-instructions-v2.md section 8.6.1 |
| api-F9 | ~~The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `trust`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|export\|import\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`.~~ | removed | 0.1.0 | test | build-instructions-v2.md section 8.4; user request 2026-12-22; replaced by D00132 |
| api-F10 | ~~The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `trust`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `notify send\|status\|session`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|export\|import\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`.~~ | removed | 0.2.0 | test | build-instructions-v2.md section 8.4; user requests 2026-12-22 and 2026-12-29 |
| api-F11 | Project commands are argument lists and run without a confirmation. | implemented | 0.2.0 | test | user request 2026-12-29 |
| api-F12 | ~~The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `notify send\|status\|session`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|export\|import\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`.~~ | removed | 0.2.0 | test | build-instructions-v2.md section 8.4; user requests 2026-12-22 and 2026-12-29 |
| api-F13 | ~~The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status\|lines\|coverage`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `notify send\|status\|session`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|export\|import\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`.~~ | removed | 0.2.0 | test | build-instructions-v2.md section 8.4; user requests 2026-12-22 and 2026-12-29; D00140 |
| api-F14 | The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status\|lines\|coverage`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `last-run`, `phase step`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `notify send\|status\|session`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|export\|import\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`. | implemented | 0.2.0 | test | build-instructions-v2.md section 8.4; user requests 2026-12-22 and 2026-12-29; D00140 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| api-1, api-2, api-3, api-4, api-5, api-6, api-7 | Callers, scripts and permission rules need one stable program with predictable behavior. | stated | D00014 |
| api-8, api-9, api-10, api-11, api-12 | Every check must end with an honest result that scripts can branch on. | stated | D00029 |
| api-13, api-14, api-15, api-16, api-17 | A skill must know in one call whether it may proceed. | stated | D00022 |
| api-18, api-19, api-20, api-21 | Project commands run on the user's machine and must never run without the user's consent. | stated | D00016 |
| api-22, api-23, api-24, api-25, api-26, api-27, api-28, api-29, api-30 | Whether a rule is verified depends on test results, which must be read in one consistent way. | stated | D00017 |
| api-31, api-32, api-33, api-34, api-35, api-36, api-37 | Hard checks of a rebuild and a review must be deterministic. | stated | D00029 |
| api-38, api-39, api-40, api-41, api-42, api-43, api-44, api-45, api-46, api-47, api-48, api-49 | Other systems must read everything the plugin knows as stable JSON and drive every step without a human. | stated | D00039 |
| api-50, api-51, api-52 | The hooks speak a protocol defined by Claude Code and the plugin must meet it exactly. | stated | D00020 |
| api-53, api-54, api-55, api-56, api-57, api-58, api-59 | A hosted agent is the reference for driving the plugin from outside. | stated | D00041 |
| api-60, api-61, api-62 | Progress of a run must be readable at any time, in the same way for both kinds of run. | stated | D00040 |
| api-63 | A skill must be able to publish its result without being able to write an invalid file. | derived | D00061 |
| api-F1, api-F2, api-F3, api-F4, api-F5, api-F6, api-F7, api-F8 | The program name, the exit codes and the exact output formats are user mandates. | stated | D00029 |
| api-64, api-65 | A user must be able to find out why a command failed, and a waiting question is not a failure. | stated | D00115 |
| api-66 | Skills passed plain file names and the call failed; the meaning is clear. | derived | — |
| api-67, api-68 | A caller must see a change made without a question, and must always learn the right next step. | derived | D00123 |
| api-F9 | The command names are user mandates; the user replaced the configuration and scaffold steps by export and import. | stated | D00121 |
| api-69 | A caller must be able to tell a prepared rebuild from an interrupted one. | derived | D00121 |
| api-70, api-F10 | Pushing changes to other systems is a wish of the user and needs the network and new commands. | stated | D00132 |
| api-71 | Sending project data away is as sensitive as running a foreign command. | derived | D00134 |
| api-72, api-73 | A front end behind a hosted agent must relate every message to its session and answer questions. | stated | D00132 |
| api-75, api-76, api-74, api-77, api-F11, api-F12 | Only trusted code owners change the settings, so a second confirmation of a reviewed change adds work without protection. | stated | D00138 |
| api-78, api-79, api-80, api-81, api-F13 | The user wants to rely on it that every wish is built and proven, with as little checking of their own as possible and without long runs. | stated | D00139 |
| api-F14 | A list that claims to be exact must match the program. | derived | D00140 |
| api-82 | Skills and other systems must get the same answer without interpreting the inbox themselves. | derived | D00153 |

## Out of scope
The internal structure of the program, and any interface for writing rules, decisions or events directly from outside.

## Open points
None.
