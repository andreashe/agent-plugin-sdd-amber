# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [0.3.0] - 2026-12-29

One command from wish to software: `/sdd-amber:implement` processes waiting wishes before it builds.

### Added

#### Build the implement area

- `/sdd-amber:implement` without arguments runs `resolve` once when something new waits in the inbox, and then builds in the same run; there is no setting for this (implement-36).
- New wishes and answered questions count as waiting; findings of `extract` and `review`, unanswered questions and wishes with an open question do not (implement-37).
- With an area, a feature or rule IDs, or with an unfinished run, the inbox is left alone and waiting wishes are named in the summary (implement-38).
- The final summary names the choices `resolve` made and the questions it left; when `resolve` could not work, nothing is built (implement-39).
- Rules an unanswered question is about are left out and named, and the other rules are built; the start is refused only when no other rule remains or when the rules or the feature were selected explicitly (implement-40).
- `sdd-amber preflight` names the wishes and answered questions that wait and reports whether `resolve` has to run before a build (api-82).
- The user documentation shows all cases in a table, and the quick start of the README shows the short way (docs-24).

### Changed

- `implement` processes waiting wishes first, without a setting for it (D00153).
- An open question leaves out its rules instead of stopping the run (D00154).

### Removed

- No longer valid: One unanswered question about a rule in scope stops the whole run (implement-28, replaced by implement-40).

## [0.2.0] - 2026-12-29

Requirements are proven before a release, changed documents are pushed to other systems, and settings no longer need a confirmation.

### Added

#### Push changed documents and exchange questions as JSON

- No subcommand performs a git write operation, and only the delivery of notifications uses the network (api-70).
- The reference integration records the runtime session it is called with before it does anything else in the project, and its client can end that session (api-72).
- The reference integration offers the questions of `request.json` and accepts answers and wishes for them: it writes them into the file first and then runs the take-over (api-73).
- `amber.json` has the keys in the order formatVersion, projectVersion, layers, areaPaths, testPaths, testCommand, testReport, testRuleTagPattern, models, architecture, lintOnEdit, lintRules, lintCheckCommand, goldenCommand, apiExportCommand, presetSources, installedPresets, hooks, extract, rebuild, implement, resolve, inbox, notifications and counters (data-95).
- The blueprint's `.gitignore` consists of exactly the six lines `.state/`, `status.json`, `progress.json`, `inbox/status.json`, `inbox/request.json` and `runtime-session-id`; an older blueprint gets a missing line when the file concerned is first written (data-96).
- A hook never calls a model, uses the network only to deliver notifications after its own work, never performs a git write operation and never writes outside `.amber/.state/`, except that the lint step runs the project's formatter on the edited file (hooks-71).
- The plugin never installs anything and makes no network request except the delivery of notifications (integrations-29).
- A project lists any number of notification targets in its settings; each target has a unique name, a kind, a switch that is off when it is missing, and a list of the document kinds it receives (notify-1).
- After every command and every hook that can change a generated document, each active target receives the documents of its list whose content differs from the last delivery to that target; a new generation time alone is no difference, and states that existed only within one command are not delivered (notify-2).
- A target can name environment conditions: it is active only when every listed variable has the given value, one of the given values or, for `*`, any value; exclusion conditions switch it off in the same way (notify-3).
- A failed delivery never changes the output or the exit code of the command, is recorded locally without secrets, and is repeated by later commands after a waiting time that grows up to five minutes (notify-5).
- The document kinds are `status`, `progress`, `audit`, `request`, `inbox`, `last-run`, `run-state` and `log`; of the change log only the lines not yet delivered are sent (notify-6).
- Every delivery names the runtime session, or `null` when none is recorded, and a new session or a changed connection makes a target receive every document again (notify-7).
- Connection values can refer to environment variables as `${NAME}`; a password written directly into the settings is a validation error, and a missing variable is a failed delivery (notify-8).
- Queues, streams and brokers receive all changed documents of one moment in one message, a web service receives one request per document (notify-9).
- A message above the size limit of its target is split into one message per document, and a document that is too large on its own is announced without its content, with its size and its file (notify-10).
- One command delivers all documents again at once or only shows what would be delivered, one shows for every target whether it is active and how the last delivery went, and one records the runtime session (notify-11).
- Access to AWS comes from the environment, the container's or machine's role or a locally configured AWS profile, and is never written to a file (notify-12).
- A delivery has a time limit per target, and hooks spend at most three seconds on deliveries (notify-13).
- The kinds of target are an AWS SQS queue, an AWS Kinesis stream, an Amazon MQ broker and a REST endpoint over HTTP or HTTPS (notify-F1).
- The message wrapper is `{"type": "amber", "version": 1, "runtimeSessionId", "time", "messages": [{"type", "time", "content"}]}`, and more message types can be added to `messages` later (notify-F2).
- The runtime session is stored in `.amber/runtime-session-id`, which git ignores (notify-F3).
- The address of a REST request contains the runtime session and the kind of document (notify-F4).
- When the project switches it on, the open questions are also kept in `.amber/inbox/request.json`, which is rewritten whenever the inbox status is rewritten; it is off by default (resolve-57).
- Each question in that file has one fixed form: ID, area, type (`single-choice`, `multiple-choice` or `text`), title, context, options with key, label and suggestion, the accepted kinds of answer, the answer, its state and an error (resolve-58).
- Another system answers by filling the answer of a question in that file and adds wishes to its request list; the take-over at the start of `resolve` transfers valid answers to `questions.md` and wishes into notes, in addition to `requests.md` (resolve-59).
- An invalid answer or wish in that file is not transferred, stays in the file with an error text and does not stop the others (resolve-60).
- Answers and wishes that were not taken over yet survive a rewrite of the file, and an answer that already stands in `questions.md` is not replaced by the file (resolve-61).
- The file for other systems is named `request.json` and is switched on in `amber.json` (resolve-F4).
- The plugin has no third-party dependency and no installation step, and only the `notify` module opens network connections (tech-20).
- The module folder names are `init`, `presets`, `extract`, `inbox`, `audit`, `status`, `release`, `migrate`, `rebuild_config`, `rebuild`, `runs`, `implement`, `arch`, `checks`, `notify`, `hooks`, `blueprint`, `cli`, `machine` and `platform` under `scripts/sdd_amber/` (tech-21).

#### Changes in the api area

- The `preflight` command reports whether a Python interpreter and a blueprint were found, the blueprint root, the format check (ok, needs-migrate, too-new), whether the reference block with the rulebook import is present, the number of open inbox items and answered and unanswered questions, whether a rebuild is in progress and its step, and the models configured (api-75).
- The next action of the project status is one of none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin or fix-validation (api-76).
- The five project commands (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) are used as soon as they are set in `amber.json`; there is no confirmation step and no command for one (api-74).
- JSON fields that reported the former confirmation stay in their documents within the schema version and always report the confirmed state; a former answer about it is accepted and ignored (api-77).
- Project commands are argument lists and run without a confirmation (api-F11).
- Linting runs only when lint on edit is on and the file lies inside the project root, outside `.amber/`, and matches a lint rule; the first matching rule is used (hooks-72).
- The session line contains only the parts that apply: an automatic migration that was just done with its backup path, open inbox items with unanswered questions, planned rules, a blueprint format that could not be migrated, and a rebuild or implement run in progress or paused with its progress (hooks-73).
- A run starts only when validation passes, no rebuild is in progress, no unanswered question concerns a rule in scope, and a test command is configured or can be chosen by the run (rule implement-21) (implement-28).
- When no test command is configured, the run chooses one itself from the project files, otherwise from the language named in the technology layer, stores it with test paths without asking; the choice is named in the start summary (implement-29).
- When project files show a test command, the skill stores it with the test paths in `amber.json` without asking, and names both in the summary (init-28).
- Switched-on targets receive deliveries without any further confirmation; switching a target on in the settings is the consent (notify-14).
- Installing `linting` stores lint rules and a project-wide lint command in `amber.json`; lint on edit is switched on at once only when the setup ran, otherwise it waits with the setup until the setup ran (presets-29).
- The architecture gate requires at least one non-removed technology rule, the settings above, and passing validation (rebuild-63).
- The status lists rules marked implemented or shortcut whose tests fail, but only when asked to run the tests; in precise mode per rule, in coarse mode as one overall result (status-33).
- The status shows validation errors, the format version, a rebuild or implement run in progress, and the number of implement assumptions (status-34).
- The project overview states one next action out of: none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, fix-validation (status-35).
- The troubleshooting page explains the Git Bash requirement on Windows, missing Python, a blocked rebuild and the hook switches (docs-21).
- The configuration page explains the permanent permission rule `Bash(sdd-amber *)`, who may change the project commands, test reports, model overrides and the retention setting for session history (docs-22).

#### Proven coverage of wishes

- `audit coverage` lists for every requirement of the features in the next release whether it is proven and otherwise why not; with `--all` for all features, with `--run-tests` including failing tests. It exits with 0 when everything is proven and with 1 otherwise (api-78).
- A requirement is proven when each of its rules is built and, for a rule verified by test, has a tagged test, or, for a rule verified by review, has a current place named as evidence, and when no reviewer verdict or strength check speaks against it (api-79).
- `audit lines <inbox file>` lists every content line of a wish with its requirements, reason and verdict, by number and without the text; `--settle` records the reason for lines that need no requirement (api-80).
- A rule verified by review is promoted only with the option `--reviewed` and at least one existing place given with `--evidence`; for a rule that is built already the same call renews its evidence (api-81).
- The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `validate`, `index`, `get`, `export`, `status`, `audit new|show|status|lines|coverage`, `decision new|show|renumber`, `rules promote`, `inbox status|answer|add|number|take-requests|archive`, `inventory`, `history-extract`, `presets list|install`, `changelog`, `migrate`, `progress`, `last-run`, `phase step`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `notify send|status|session`, `arch new|metrics|score|record|status`, `implement start|next|advance|status|pause|resume|abort`, `rebuild config|export|import|next|advance|status|pause|resume|clean` and `hook session-start|pre-tool|post-edit|stop` (api-F14).
- The file `.amber/audit/evidence.json`, written only by the command line, holds per rule the reviewer's verdict with file, lines and a hash of these lines, the archived wishes with accepted lines, and the accepted open requirements; it contains no timestamps and no user wording (data-97).
- A named place counts as outdated when its lines no longer stand anywhere in that file; moving them inside the file does not outdate it (data-98).
- The reviewer of the review loop gives a verdict (met, not-met or unsure) for every rule the run built or has to confirm by review, and for no other rule; met names at least one place (file and lines). The gate refuses a missing verdict, a place that does not exist and a not-met without a finding (implement-30).
- A later review round asks again only for rules that were not met, that a fixed finding names, or whose named place changed (implement-31).
- While the review loop is on, the planned rules verified by review (of areas of ready features and of all layers) are given to the reviewer; when the run ends, those with the verdict met and without an open finding are set to implemented, the others stay planned (implement-32).
- The test strength check is off by default and is switched on with `implement.testStrength.enabled`; it changes the lines the reviewer named for a rule in a temporary copy of the project and expects a tagged test of that rule to fail; the project itself is never changed (implement-33).
- A rule whose tests notice none of the tried changes goes once to the test writer, who adds a test, and is checked again; a rule that stays weak is recorded with the open findings of the run (implement-34).
- The strength check ends after a configured time (5 minutes by default) and names the rules it did not reach; when the tests do not run in the copy or do not use its code, it reports that it could not be performed. It never blocks a run (implement-35).
- A release stops and names the open requirements when a feature with rules in this release has a requirement that is not proven; features without rules in this release do not matter (release-18).
- The user can accept named open requirements for a release with an option, which is recorded; the project setting `release.requireCoverage` (on by default) switches the stop off. No skill accepts a gap by itself (release-19).
- Every content line of a wish is matched by at least one requirement of an audit event or by a stated reason why it needs none; front matter, comments, separators and headings with text below them are no content (resolve-62).
- Before a wish leaves the inbox, a fresh reviewer that did not write the requirements compares every content line with the requirements and rules made from it; its verdict per line is met, missing, different or unsure, and only met settles the line (resolve-63).
- The archive command refuses a wish with unsettled lines and names them; only the user can accept the gaps with an option, and accepted lines are recorded (resolve-64).
- Lines the reviewer rejects are corrected once and checked again; what is still rejected becomes a question to the user and the wish stays in the inbox (resolve-65).
- Lines are checked only in notes from people and other systems, and the project setting `resolve.wishCheck` (on by default) switches the check off (resolve-66).
- Inbox content is read and written by a resolver agent and read by the reviewer that compares a wish with its requirements, so the main conversation receives only short results (resolve-67).
- The status shows how many requirements of the features in the next release are proven and names the open ones (status-36).

### Changed

- The AgentCore reference integration's code lives in examples/, its pages in docs/integration/ (D00131).
- Changed documents are pushed to configured targets, the only network use of the program (D00132).
- Targets are reached with the standard library and secrets come from the environment (D00133).
- Questions and answers share one JSON file for other systems (D00135).
- Hooks and the plugin may deliver notifications over the network (D00136).
- Coverage of wishes is checked line by line and required for a release (D00139).
- Existing rules are now proven by tests or by a named place in the instructions or documents; 16 outdated rules were removed or replaced by the current behavior (D00140-D00152).

### Removed

- No longer valid: No subcommand uses the network or performs a git write operation (api-3).
- No longer valid: The `preflight` command reports whether a Python interpreter and a blueprint were found, the blueprint root, the format check (ok, needs-migrate, too-new), whether the reference block with the rulebook import is present, the command trust state, the number of open inbox items and answered and unanswered questions, whether a rebuild is in progress and its step, and the models configured (api-13).
- No longer valid: The five project commands (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) are executed only when the SHA-256 hash of their canonical JSON equals the hash stored in `.amber/.state/trust.json` (api-18).
- No longer valid: The trust command prints the project commands and stores their hash; with `--check` it only reports (api-19).
- No longer valid: When the hashes differ, hooks skip the commands silently, skills stop and explain, and the session line says so (api-20).
- No longer valid: A rule verified by review is promoted only when the option `--reviewed` is given (api-29).
- No longer valid: The next action of the project status is one of none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, trust-commands or fix-validation (api-69).
- No longer valid: `amber.json` has the keys in the order formatVersion, projectVersion, layers, areaPaths, testPaths, testCommand, testReport, testRuleTagPattern, models, architecture, lintOnEdit, lintRules, lintCheckCommand, goldenCommand, apiExportCommand, presetSources, installedPresets, hooks, extract, rebuild, resolve and counters (data-58).
- No longer valid: The blueprint's `.gitignore` consists of exactly the four lines `.state/`, `status.json`, `progress.json` and `inbox/status.json` (data-68).
- No longer valid: A hook never calls a model, never uses the network, never performs a git write operation and never writes outside `.amber/.state/`, except that the lint step runs the project's formatter on the edited file (hooks-4).
- No longer valid: Linting runs only when lint on edit is on, the commands are trusted, and the file lies inside the project root, outside `.amber/`, and matches a lint rule; the first matching rule is used (hooks-23).
- No longer valid: The session line contains only the parts that apply: an automatic migration that was just done with its backup path, open inbox items with unanswered questions, planned rules, a blueprint format that could not be migrated, untrusted project commands, and a rebuild or implement run in progress or paused with its progress (hooks-69).
- No longer valid: A run starts only when validation passes, the project commands are trusted, no rebuild is in progress, no unanswered question concerns a rule in scope, and a test command is configured or can be chosen by the run (rule implement-21) (implement-1).
- No longer valid: When no test command is configured, the run chooses one itself from the project files, otherwise from the language named in the technology layer, stores it with test paths and records command trust for it without asking; the choice is named in the start summary (implement-21).
- No longer valid: While the review loop is on, the planned rules verified by review (of areas of ready features and of all layers) are given to the reviewer to check; when the run ends, those that no open finding names are set to implemented, the others stay planned (implement-26).
- No longer valid: When project files show a test command, the skill stores it with the test paths in `amber.json` and records command trust for it without asking, and names both in the summary (init-25).
- No longer valid: The plugin never installs anything and never makes a network request (integrations-27).
- No longer valid: Installing `linting` stores lint rules and a project-wide lint command in `amber.json` and records command trust only after the user confirmed the commands; lint on edit is switched on at once only when the setup ran, otherwise it waits with the setup until the setup ran (presets-27).
- No longer valid: The architecture gate requires at least one non-removed technology rule, the settings above, and passing validation; on passing, command trust is recorded for the new commands (rebuild-18).
- No longer valid: Reading and writing of inbox content is done by a resolver agent, so the main conversation receives only short results (resolve-7).
- No longer valid: The status lists rules marked implemented or shortcut whose tests fail, but only when asked to run the tests and the test command is trusted; in precise mode per rule, in coarse mode as one overall result (status-10).
- No longer valid: The status shows validation errors, the format version, the command trust state, a rebuild or implement run in progress, and the number of implement assumptions (status-18).
- No longer valid: The project overview states one next action out of: none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, trust-commands, fix-validation (status-32).
- No longer valid: The troubleshooting page explains the Git Bash requirement on Windows, missing Python, untrusted commands, a blocked rebuild and the hook switches (docs-10).
- No longer valid: The configuration page explains the permanent permission rule `Bash(sdd-amber *)`, command trust, test reports, model overrides and the retention setting for session history (docs-11).
- No longer valid: The plugin has no third-party dependency, no installation step and no network access (tech-2).
- No longer valid: The module folder names are `init`, `presets`, `extract`, `inbox`, `audit`, `status`, `review`, `release`, `migrate`, `rebuild_config`, `rebuild`, `runs`, `implement`, `arch`, `hooks`, `blueprint`, `cli`, `machine` and `platform` under `scripts/sdd_amber/` (tech-6).

### Fixed

- The launchers keep their line endings when git converts them on checkout (operations-8; D00148).
- The review also looks at the assumptions a finished build run recorded as a decision (review-8).

### Security

- Settings in amber.json are trusted, there is no confirmation command (D00138).

## [0.1.0] - 2026-12-23

First release.

### Added

- All plugin logic is written in Python 3.9 or newer using only the standard library (tech-1).
- Python 3.9 syntax and library features are the upper bound for plugin code (tech-10).
- The plugin's tests are written with the standard `unittest` module and run by `python tests/run.py`, which writes a JUnit XML report to `tests/reports/junit.xml` (tech-11).
- Test names carry the ID of the rule they verify in square brackets (tech-12).

#### Build the api area

- All plugin functions are subcommands of one program named `sdd-amber` (api-1).
- Every subcommand prints human-readable output by default and offers `--json` for machine-readable output; hook subcommands speak the hook protocol instead (api-2).
- No subcommand uses the network or performs a git write operation (api-3).
- Files are written atomically, as UTF-8, keeping the line-ending style of an existing file (api-4).
- A subcommand that changes blueprint files prints the list of changed files (api-5).
- Every subcommand that changes the blueprint appends one line to the local change log with the time, command, skill, changed references and result (api-6).
- The change log is rotated at 5 MB and the old part receives a numeric suffix (api-7).
- A check ends with pass (exit code 0), fail (exit code 1, also for validation errors) or unverified (exit code 3) (api-8).
- A check that could not be performed (no adapter configured, YAML not readable, command not trusted) is reported as unverified and never as passed (api-9).
- Exit code 2 means the command could not run at all: wrong arguments, no blueprint or no Python version (api-10).
- The inbox status command additionally uses the exit codes 10 and 11 (api-11).
- With `--json`, a failing command still prints a document with the schema `sdd-amber/error`, schema version 1 and an error with code, message and reference (api-12).
- The `preflight` command reports whether a Python interpreter and a blueprint were found, the blueprint root, the format check (ok, needs-migrate, too-new), whether the reference block with the rulebook import is present, the command trust state, the number of open inbox items and answered and unanswered questions, whether a rebuild is in progress and its step, and the models configured (api-13).
- Without a blueprint every skill except `init` stops and points to `/sdd-amber:init` (api-14).
- When the rulebook import is missing a skill reads `.amber/README.md` itself first; when it is present the rulebook is not read again (api-15).
- Every skill ends by writing its result (skill, start, end, result, summary, changed references, questions asked, next action) to the skill's last-run file (api-16).
- A skill that asks questions accepts its answers as a JSON file through `--answers <path>` (api-17).
- The five project commands (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) are executed only when the SHA-256 hash of their canonical JSON equals the hash stored in `.amber/.state/trust.json` (api-18).
- The trust command prints the project commands and stores their hash; with `--check` it only reports (api-19).
- When the hashes differ, hooks skip the commands silently, skills stop and explain, and the session line says so (api-20).
- The test command runs with the project root as working directory, without a shell, with a time limit of 30 minutes (api-21).
- In precise mode the program runs the test command and reads the JUnit report; a test belongs to a rule when the tag pattern matches its name, also tried against class name plus name (api-22).
- A test counts as passed only when it has no failure, error or skipped element, and a rule passes when at least one test is tagged with it and all its tagged tests passed (api-23).
- When the report is missing or older than the start of the run, every test counts as not passed (api-24).
- In coarse mode, the program scans the test files for rule tags and runs the test command; when it exits with 0, every rule with at least one tag passes, otherwise no rule passes (api-25).
- The tag scan is also used to find rules without tests and tests with unknown rule IDs (api-26).
- The promote command runs the tests and sets every given planned rule that passes to implemented with `Since: unreleased` (api-27).
- A rule that does not pass stays planned and is listed with the reason (no tagged test or a failing test) (api-28).
- A rule verified by review is promoted only when the option `--reviewed` is given (api-29).
- The promote command accepts rule IDs, a whole area or all planned rules (api-30).
- The fingerprint command stores hashes of test files and protected files per area and verifies them, reporting changed, deleted and, for locked globs, added files (api-31).
- The progress command ticks a rule's checkbox only when all tests tagged with the rule pass, and its verify option fails when any test item is unticked (api-32).
- The golden command runs every golden case through the configured adapter and compares the output with the expected file using the case's compare mode; a case whose adapter exits non-zero fails, and without an adapter all cases are unverified (api-36).
- The lock command creates an empty test lock to protect all tests and removes it again; removing is refused during a rebuild (api-37).
- Every JSON document the plugin writes or prints starts with `schema` (`sdd-amber/<name>`) and `schemaVersion`, and within a schema version fields are only added, never removed or renamed (api-38).
- Every JSON document and every JSON output has a JSON Schema shipped with the plugin, and the output validates against it (api-39).
- JSON uses camelCase keys, ISO 8601 timestamps with offset, paths relative to the blueprint root with forward slashes, `null` for unknown, UTF-8, two-space indentation and a fixed key order (api-40).
- Committed documents such as the audit index contain no timestamps, so they change only when their content changes (api-41).
- The project status file holds the plugin version, the blueprint's root, format version, project version and validity, the next action, the inbox state, the rule counts, the feature counts, the runs and the last runs, only as counts, states and references to detail files (api-42).
- Every entry is referenced by one string format: `area:`, `layer:`, `rule:`, `rationale:`, `decision:`, `event:`, `req:`, `question:`, `comparison:`, `finding:`, `golden:` and `file:` followed by the ID, and a reference object carries `ref` and, where known, `path`, `line` and `anchor` (api-44).
- The command `get <ref>` resolves any reference and prints its reference, path, line, anchor, kind and parsed data, and exits with 1 for an unknown reference (api-45).
- The export command prints the whole blueprint as one JSON document with all entries and all reference links in both directions (api-46).
- Rules, decisions and events are never written from outside directly (api-47).
- The run state files have the fixed keys schema, schemaVersion, kind, state (running, paused, blocked, done, aborted), reason, step, area, attempt, startedAt, updatedAt, scope, progress, blocked and assumptions (api-48).
- A file path in a hook input is absolute and may use backslashes on Windows (api-52).
- The reference integration's request has the schema `sdd-amber/agentcore-request` with the fields action, args, answers, model and project, and its response has the schema `sdd-amber/agentcore-response` with action, ok, result, status, progress, workspace and error (api-53).
- `progress.json` has the schema `sdd-amber/progress` and fixed phase IDs, and it is the same structure for `implement` and rebuild runs (api-60).
- The status commands of runs print the same information live as JSON, including the stalled flag, and can print the complete rule list (api-62).
- The command `last-run` writes a skill's result file after validating it, takes the next action from the project status, refreshes the project status file and refuses invalid input with exit code 2 without writing (api-63).
- The exit codes are 0 (pass), 1 (fail), 3 (unverified) and 2 (the command could not run), and the inbox status command uses 0, 10, 11 and 2 (api-F2).
- A failing command with `--json` prints `{ "schema": "sdd-amber/error", "schemaVersion": 1, "error": { "code", "message", "ref" } }` (api-F3).
- Project commands are argument lists and run only when trusted (api-F5).
- The ID patterns of references are fixed: areas and layers `[a-z][a-z0-9]*(-[a-z0-9]+)*`, decisions `D\d{5,}`, events `E\d{5,}`, requirements `E\d{5,}\.R\d+`, questions `Q\d+`, comparisons `A\d{5,}` (api-F7).

#### Build the integrations area

- Every command that exits with a non-zero code appends a line with time, command, arguments, exit code and the first message line to `.amber/.state/errors.jsonl` (api-64).
- The option `--exit-zero` of `inbox status` makes the command exit 0 whenever it ran, whatever the inbox state is (api-65).
- `last-run` takes a plain path as a file reference and a plain ID as the reference of its kind (api-66).
- Processes that change blueprint files at the same time never lose an update and never give out the same ID twice; a crashed process leaves no lock behind (data-94).
- Session history is read only when the user typed the argument `--history`; the skill never asks about it (extract-28).
- Areas that the chunks suggest and that do not exist yet are created without asking, and the cost notice never needs a confirmation (extract-29).
- The stop check collects planned rules of areas whose source files were edited (not of areas whose spec alone was edited), and the non-removed rules of areas whose source files or spec were edited that no audit event mentions (hooks-66).
- Only the reviewer may write the review findings files under `.amber/.state/review/` (hooks-67).
- While a run is running and has made no progress since the previous block, the stop check allows the stop; it pauses the run with the reason 'stopped without progress' unless the current step was handed out and the run is not stalled, in which case the run keeps running (hooks-68).
- A path counts as outside the project only when it is outside both by its written form and after symbolic links and junctions are resolved (hooks-65).
- A readiness point fails only when a line, or the value after a label on a line, starts with "not ready", "not passed" or "failed", or when a task-list box is unticked; the same words inside a sentence do not fail it (implement-20).
- When no test command is configured, the run chooses one itself from the project files, otherwise from the language named in the technology layer, stores it with test paths and records command trust for it without asking; the choice is named in the start summary (implement-21).
- When a run ends, the assumptions the agents recorded become decision records with origin ai, linked to the rules they name, and the notes leave the inbox, so that they cause no questions (implement-22).
- When a run ends done with no blocked area, the skill starts the release skill without arguments and reports its result in the summary (implement-23).
- After the docs step a fresh reviewer checks the run and writes its findings to local state, never to the inbox; findings of severity high or medium that were never sent before go to a fix step followed by another review, while review rounds are left (default 2, configurable, 0 switches the loop off) (implement-24).
- A finding is sent to a fix at most once; findings that come back after their fix and new findings of the last round stay unresolved and become one decision with status shortcut when the run ends; the progress shows the review round, the maximum and the open, fixed and unresolved findings (implement-25).
- While the review loop is on, the planned rules verified by review (of areas of ready features and of all layers) are given to the reviewer to check; when the run ends, those that no open finding names are set to implemented, the others stay planned (implement-26).
- When an installed preset has setup commands that never ran, the run gets a tools step before the docs step whose gate requires the project lint check to pass and the tests to stay green; on success the settings that waited for the setup are switched on; a tools step that keeps failing is skipped and does not block the run (implement-27).
- The skill needs no argument and asks the user nothing: it creates the standard files and reference blocks and ends with a summary (init-24).
- When project files show a test command, the skill stores it with the test paths in `amber.json` and records command trust for it without asking, and names both in the summary (init-25).
- Skills are invoked as `/sdd-amber:<skill-name>` and agents are addressed as `sdd-amber:<agent-name>` (integrations-12).
- The plugin uses only the plugin-agent frontmatter fields `name`, `description`, `tools`, `model` and `maxTurns` (integrations-13).
- The documented headless invocation is `claude -p "/sdd-amber:<skill> <args>" --output-format json` with an explicit tool allowance and permission mode, run in the project directory with the plugin enabled (integrations-15).
- A headless run never uses the option that skips plugin hooks (integrations-16).
- The reference integration passes `setting_sources` with only `project`, a deny list for network tools and git writes, and checks that `sdd-amber` appears in the SDK's initialization message, failing the request otherwise (integrations-19).
- The reference integration's container image uses Python 3.10 or newer, targets ARM64, installs no separate Claude Code, runs as a non-root user and contains no credentials (integrations-20).
- The reference integration reports long-running skill work as busy through the platform's mechanism and never blocks its entrypoint (integrations-21).
- The reference integration's client uses session IDs of at least 33 characters (integrations-22).
- The reference integration pins the Bedrock models through environment variables and accepts only the aliases `sonnet`, `opus` and `haiku` in a request (integrations-23).
- Skill actions of the reference integration are resumable, because a platform session ends after 8 hours (integrations-24).
- The program needs only a Python interpreter of version 3.9 or newer and the standard library (integrations-25).
- The plugin never installs anything and never makes a network request (integrations-27).
- Project commands are started without a shell, with the first element resolved by the system's executable search, including `.cmd` and `.bat` files on Windows (integrations-28).
- When no supported language is known, installing `linting` installs the rules, states "none chosen yet" for the tools and writes no question; installing it again once a language is known (project files or the technology layer) fills in the tools (presets-26).
- Installing `linting` stores lint rules and a project-wide lint command in `amber.json` and records command trust only after the user confirmed the commands; lint on edit is switched on at once only when the setup ran, otherwise it waits with the setup until the setup ran (presets-27).
- When an implement run starts, every installed language preset whose tools were never chosen gets the tools of the known language, also when its tools section holds other text, without a question (presets-28).
- The skill takes the proposed version or the argument without asking, and for a patch release lists the fixes from the blueprint and read-only git subjects (release-15).
- Version numbers in project files change only with the argument `--bump-files`; the release never creates a tag or a commit (release-16).
- The release skill can be started by the model as well as by the user (release-17).
- The skill never asks the user in the conversation and never calls the question tool; new questions are written to `questions.md`, and answers are read from there or from an optional answers file (resolve-50).
- Findings from an extraction never lead to a question, also not when they are unclear, suspicious, contradictory or incomplete; the resolver settles every finding itself (resolve-51).
- A finding is settled in this order: the user's own instruction from the session history decides, the later one when two differ; otherwise what the software does today is kept; only an evident defect is replaced by the conventional correct behavior, and a detail without meaning for the user is left out of the rules (resolve-52).
- A rule settled from a finding that differs from what the software does today is written as planned and belongs to a feature event, so that `implement` corrects the software (resolve-53).
- The resolver also decides every open point of other inbox content; a newer wish of the user replaces older rules and decisions, a finding without a user behind it never does, and stored data and contracts get a compatible solution or one with a migration. A question is written only for a fact or a literal text that nobody but the user can know and that has no usable stand-in, or when a project setting asks for a confirmation or a reason (resolve-54).
- A choice between solutions with structural consequences that the resolver cannot rank itself goes to the architecture comparison and not to the user, also when no architecture trigger applies (resolve-55).
- The choices made while settling an extraction are recorded in a decision of origin AI, and the summary names the ones that change the software and says that a note in `requests.md` changes any of them (resolve-56).
- Every skill without a run state writes `.amber/progress.json` with the skill as kind, its steps and the current step, from its start check to its end, unless an implement or rebuild run is open (status-29).
- A skill started by another skill while that skill's progress is open does not replace that progress (status-30).
- `inbox/status.json` is rewritten by every command that changes inbox files, and an area list in a note header may be written with or without square brackets (status-31).

#### Build the migrate area

- The result of the `preflight` command names a migration it carried out: from and to version, whether the rulebook was replaced, and the backup path (api-67).
- The session line contains only the parts that apply: an automatic migration that was just done with its backup path, open inbox items with unanswered questions, planned rules, a blueprint format that could not be migrated, untrusted project commands, and a rebuild or implement run in progress or paused with its progress (hooks-69).
- Before changing anything the command copies `.amber/` (without `.state/` and `inbox/archive/`) to `.amber/.state/backup-<timestamp>/` and prints that path (migrate-1).
- A dry run prints the planned changes and writes nothing (migrate-2).
- Migration steps are applied in order, one per format version, and the changes are reported (migrate-3).
- Anything ambiguous is written to `inbox/migrate-<date>.md` instead of being guessed (migrate-4).
- When the blueprint's format version is higher than the plugin supports, the command stops and says the plugin must be updated, and every skill stops likewise (migrate-5).
- The managed block of `.amber/README.md` is replaced when the plugin ships a newer rulebook, even if the format version is unchanged, and the rest of the file stays untouched (migrate-7).
- The first release contains the migration framework with no steps, proven by a test with a synthetic version-0 fixture (migrate-8).
- When a session or a skill starts and the plugin ships a newer blueprint format or a newer rulebook than the blueprint has, the migration runs by itself, with the usual backup and without a question (migrate-10).
- An automatic migration is reported once with the backup path: in the session start line or in the result of the skill's start check (migrate-11).
- When an automatic migration is not possible, nothing is changed; with an outdated format every skill except `migrate` and `status` then stops and points to `/sdd-amber:migrate`, and the session start line mentions it (migrate-12).
- The skill `migrate` applies the planned changes without asking for a confirmation (migrate-13).

#### Build the rebuild-config area

- When a rebuild is prepared but not started and the inbox needs nothing, the next action of the project status is starting the rebuild (api-68).
- The next action of the project status is one of none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, trust-commands or fix-validation (api-69).
- The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `trust`, `validate`, `index`, `get`, `export`, `status`, `audit new|show|status`, `decision new|show|renumber`, `rules promote`, `inbox status|answer|add|number|take-requests|archive`, `inventory`, `history-extract`, `presets list|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `arch new|metrics|score|record|status`, `implement start|next|advance|status|pause|resume|abort`, `rebuild config|export|import|next|advance|status|pause|resume|clean` and `hook session-start|pre-tool|post-edit|stop` (api-F9).
- `init` also creates the folder `.amber/rebuild/import/` with a short page that says which files belong there and what to do next; when an export already lies there, the summary names `/sdd-amber:rebuild-import` as the next step (init-26).
- Only `init` creates `.amber/`; no other skill creates one as a side effect (init-27).
- The architecture, skeleton, tests, code and documentation steps receive the list of files the user added to `.amber/rebuild/import/`; a wish about technology or design there is binding for the architect, and for behavior the rules win over this material (rebuild-49).
- A rule that was only planned in the source becomes implemented with `Since: unreleased` when its tests pass in the rebuild (rebuild-50).
- Started in a project that is not prepared for a rebuild, the skill changes nothing and names the steps in order: export in the old project, copy the export into the import folder, import here (rebuild-51).
- When a pause after the architecture was asked for, the run becomes paused, says first that the software is not built yet and that starting the skill again builds it, and then shows a summary of the technology, module mapping, data migration plan and configured commands (rebuild-52).
- When the rebuild finishes, the changelog of the source is placed in the project root, unless the project already has one (rebuild-53).
- When the rebuild finishes, the open points its agents noted on the way are collected in the assumptions file and the single notes are archived; notes of the user and items that came with the import stay as they are (rebuild-54).
- The test and code steps of an area that has no rule, fixed requirement, golden case, contract or attachment are skipped (rebuild-55).
- The step order is: setup, architecture variants, judging passes, architecture, optional pause, skeleton, per area tests red then code green, refactor, verification, optional review loop, documentation, done (rebuild-56).
- After the verification a fresh reviewer checks the whole project and writes its findings to local state, never to the inbox; findings of severity high or medium that were never sent before go to a fix followed by another review, while review rounds are left (the same setting as for implement). A review that cannot be completed ends the loop and never blocks the rebuild (rebuild-57).
- A finding of the review is sent to a fix at most once; what comes back or is found in the last round becomes one decision with status shortcut when the rebuild ends (rebuild-58).
- A fix passes only when the lint check and all hard checks of the verification pass again, and the report is written anew (rebuild-59).
- Planned rules verified by review that the rebuild's checklist does not contain, such as the technology rules of a new design, are checked by the reviewer and become implemented when the rebuild ends and no open finding names them (rebuild-60).
- When a rebuild is done, the skill starts the release without asking, as after implement; a rebuild without any changed rule is released as a patch version (rebuild-61).
- The list of steps is complete from the start of a run, so the step total does not change, except that a repair attempt and each further round of the review loop add steps (rebuild-62).
- The configuration file `rebuild.md` has the headings Layers, Models, Options and Build order with `key: value` lines and a numbered build order, and an unknown key is an error (rebuild-config-12).
- The export writes one folder, `.amber/rebuild/export/`, with everything the new project needs: the blueprint with its decisions, audit trail, attachments and golden cases, the changelog, the open inbox items, a description of the source project and a start page with the next steps (rebuild-config-20).
- The export contains no source code, no tests, no documentation, no local state and no files of an earlier rebuild (rebuild-config-21).
- The export refreshes the generated indexes first; when validation still reports errors, or a run is active, it lists the reasons, writes nothing and leaves an earlier export untouched (rebuild-config-22).
- The export skill repairs format damage that does not change any meaning (for example a stray character before a title) without asking and names each repair; it asks the user only when the fix needs a decision about content (rebuild-config-23).
- Open inbox items never stop an export: they are exported and named, the import puts them into the inbox of the new project without overwriting a file there, and the rebuild report lists them (rebuild-config-24).
- A repeated export replaces the earlier export completely (rebuild-config-25).
- The export describes the detected aspects of the source with their current value where it is known: programming language, framework, and every layer besides technology that has a rule or a decision (rebuild-config-26).
- The export asks no question and reports, for information only, the rules without a test, the rules verified by review only, and the shortcuts (rebuild-config-27).
- The import takes the export from `.amber/rebuild/import/`, either directly in that folder or in one folder inside it; when there is no export, or more than one, it changes nothing in the blueprint and says what to copy where (rebuild-config-28).
- The import skill asks one thing: rebuild with everything as it was, or choose from the list of detected aspects what to change, with an optional wish for each chosen aspect; after that it prepares the project without another question (rebuild-config-29).
- A layer is set free when one of its aspects is to change and is kept otherwise; changing the programming language or the framework frees the technology layer, and the one of the two that was not chosen is recorded as to be kept (rebuild-config-30).
- The choices and wishes are written to `.amber/rebuild/import/choices.md`, which the user may edit before the rebuild starts (rebuild-config-31).
- The import fills a project whose blueprint has no rule, no decision and no audit event at once; in any other project it changes nothing unless replacing is chosen explicitly, and then it first makes a backup of the blueprint and names its place (rebuild-config-32).
- The import prepares and validates everything aside first, so an import that fails leaves the project unchanged (rebuild-config-33).
- In the imported blueprint every implemented and shortcut rule becomes planned with `Since` reset to `—`, and the original status and `Since` are remembered so both are restored when the tests of the rule pass (rebuild-config-34).
- When the technology layer is free, the technology-specific settings (area paths, test paths, test command, test report, lint rules, project-wide lint command, golden command, API export command) are cleared and lint on edit is switched off (rebuild-config-35).
- The proposed build order puts `data` first and `api` and `integrations` last and leaves out areas whose spec is 'Not applicable' and has no rules (rebuild-config-37).
- The old code is used only when the user asks for it and the source project can be reached, and then as reference only, never as a template (rebuild-config-38).
- The import refuses to run in the source project itself and while the project has a rebuild that is not archived (rebuild-config-39).
- An export in an older blueprint format is migrated during the import, and an export in a newer format is refused with the advice to update the plugin (rebuild-config-40).
- The import ends by telling the user that further material may be added to `.amber/rebuild/import/`, that wishes about behavior belong in `.amber/inbox/requests.md`, and that `/sdd-amber:rebuild` in the same project is the next step (rebuild-config-41).
- The command line prints `rebuild.md` as JSON (rebuild-config-42).
- Everything the user was not asked gets a default that is shown in the summary and can be changed in `.amber/rebuild.md` before the start: models from the project settings, old code not used, shortcuts kept, build order from the proposal, a review at the end, and no pause after the architecture, also when the technology changes (rebuild-config-43).
- The import leaves the changelog of the source in the import folder and does not place it in the project root (rebuild-config-44).
- The two steps are the skills `rebuild-export`, started in the old project as `/sdd-amber:rebuild-export`, and `rebuild-import`, started in the new project after `init` as `/sdd-amber:rebuild-import`; both can be started only by the user (rebuild-config-F3).
- The user never has to copy anything by hand other than the content of the export folder into the import folder (rebuild-config-F4).
- The project overview states one next action out of: none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, trust-commands, fix-validation (status-32).

#### Build the architect area

- No comparison runs when an existing decision with origin user already settles the question, or when the same topic has a comparison from less than 30 days ago whose winner still applies (architect-7).
- A comparison gets the next comparison ID (five digits) with a folder containing the brief and the state, and the models to use are printed (architect-10).
- The brief states the problem, the rules and fixed requirements in scope, the constraints and three to five change scenarios (architect-11).
- The designer writes at most the configured number of variants (1 to 3), fewer when there are fewer genuinely different options, and no near-duplicates (architect-12).
- With only one viable variant the judging steps are skipped and the decision records 'no real alternative' (architect-13).
- A variant is excluded when a non-removed rule or fixed requirement in scope is assigned to no component (architect-14).
- When all variants are excluded, the designer gets one repair attempt with the list of uncovered rules; if they fail again the comparison ends as blocked and an inbox item is written (architect-15).
- The metrics are computed by the command line: counts of components, interfaces and dependencies, fan-in and fan-out, new components and interfaces, dependency cycles, layer violations, touched components per scenario and the ratio of components to rules in scope (architect-16).
- A variant file is limited to about 150 lines of content and the brief to about 100 (architect-17).
- The default weights are 15, 15, 15, 10, 20, 15 and 10 for the criteria above, configurable as non-negative integers (architect-20).
- Each score carries one or two sentences of evidence naming components, interfaces or dependencies of the variant (architect-21).
- A score file in which a cited name does not exist in the variant is rejected and the judge is run again once (architect-22).
- Dependency structure, change effort and build effort follow the computed metrics, and the judge may deviate by at most one point and must say why (architect-23).
- The weighted score of a variant in one pass is the sum of weight times score divided by the sum of the weights, and its final score is the average over the passes (architect-24).
- The second judging pass receives the same input with the variants in reverse order and is run by a fresh agent (architect-25).
- The passes agree when they have the same winner; otherwise a third pass runs with the architect model and the order b, c, a, and the final score averages all three passes (architect-26).
- When the two best final scores differ by less than the tie margin (default 0.25), the variant without cycles and layer violations wins, then the lower build effort, then the lower average scenario count, then variant a (architect-27).
- The designer uses the model configured for architect (default opus) and the judges the model configured for judge (default sonnet) (architect-28).
- Recording a comparison writes `result.md` with all scores per criterion and pass, the evidence, the metrics, whether the passes agreed and the tie-break used (architect-29).
- Recording creates a decision record in the technology layer with the winner, the scores and the rejected variants under alternatives considered, with origin user only when the user started the comparison and the winner matches their stated preference, and links the comparison folder (architect-30).
- When the winner supersedes an existing technology decision, the supersede links are set (architect-31).
- Recording creates an architecture audit event (architect-32).
- An interrupted comparison continues from its state file with the next `/sdd-amber:architect` or the next trigger (architect-33).
- Coverage of requirements is a knock-out criterion, and a variant that fails it is excluded before judging (architect-F2).
- The judge scores in two passes with swapped order, and the strong model judges only when the passes disagree (architect-F3).

#### Build the data area

- The blueprint is the folder `.amber/`, and its root is the nearest directory, starting at the current directory and walking up, that contains `.amber/amber.json` (data-1).
- A repository may contain several blueprints; one session works with exactly the nearest one (data-2).
- The project root is the directory that contains `.amber/`, and all relative paths in `amber.json` are relative to it (data-3).
- Area and layer IDs are the folder names, match `[a-z][a-z0-9]*(-[a-z0-9]+)*`, are at most 30 characters long and are unique across areas and layers (data-4).
- Every area and layer folder contains exactly the standard files `spec.md` and a `decisions/` folder with an `index.md` (data-6).
- The cross-cutting areas `data`, `api` and `integrations` exist in every blueprint; when one does not apply, its Purpose says 'Not applicable.' and its rule table is empty (data-7).
- `behavior/overview.md` has the sections What and why, Areas (a table with the columns Area, Description and Keywords) and optionally Cross-cutting behavior (data-8).
- Validation reports an error when an area folder is missing from the overview table or the table lists an area without a folder (data-9).
- A spec file has the area or layer marker comment, then the sections Purpose, Rules, Fixed requirements, Rationale, Out of scope and Open points in this order, and layer specs add a section Current tools (replaceable) after Rules (data-13).
- The rule table has the columns ID, Rule, Status, Since, Verify and Decision, and the fixed requirement table has ID, Requirement, Status, Since, Verify and Source (data-14).
- Rule IDs are `<area>-<n>` and fixed requirement IDs are `<area>-F<n>` (for layers `<layer>-<n>` and `<layer>-F<n>`), with `<n>` a positive integer without leading zeros (data-15).
- IDs are never reused and never renumbered; the next number is the highest ever used in that table plus one, and removed rules stay in the table (data-16).
- The status of a rule is one of planned, implemented, shortcut or removed (data-17).
- A planned rule has `Since` equal to `—`; an implemented rule has `unreleased` until a release replaces it with the version number (data-18).
- The `Verify` value is `test` (checked by behavior tests tagged with the rule ID) or `review` (checked by a reviewer), and the status report counts the review rules per area (data-19).
- A rule with status shortcut references a decision with status shortcut (data-20).
- A removed rule stays in the table, its text struck through, and the removing decision is appended to its Decision column; validation reports a removed rule without a decision (data-21).
- A literal pipe character inside a table cell is written with a preceding backslash (data-23).
- The status report warns when a spec file has more than 300 lines (data-25).
- A rule that references a superseded decision is reported as a warning (data-26).
- The Rationale table has the columns Rules, Reason, Basis and Origin, where Basis is `stated`, `derived` or `not stated` and Origin is an audit event or decision ID (data-29).
- Validation warns when a non-removed rule has no rationale entry and when an entry names an unknown rule (data-33).
- A decision record is the file `D<nnnnn>-<kebab-title>.md` whose header has exactly the keys Status, Date, Version, Origin, Supersedes and Rules in this order, followed by the sections Context, Decision, Consequences and Alternatives considered (data-35).
- The status of a decision is `accepted`, `superseded by D<nnnnn>`, `rejected` or `shortcut`, its origin is `user` or `ai`, and its version is `unreleased` until a release replaces it (data-36).
- After creation only two things in a record may change: its Status line, to superseded, and its Version line, once, from unreleased to a version number (data-37).
- A decision that supersedes another sets `Supersedes`, and validation reports a supersede link that is not set in both directions and a supersede cycle (data-38).
- Decision IDs are global per blueprint, five digits, ascending, and allocated only by the command `decision new`, which scans the whole blueprint for the highest ID (data-39).
- A new decision is created from the template with today's date and `Version: unreleased`, updates the Status line of superseded records, refreshes the index and prints the file path (data-40).
- The decision file lives in the `decisions/` folder of the area or layer of the first rule listed, or of the area it is mainly about when no rule is listed (data-41).
- The command to show a decision finds a record wherever it lives and prints its path and content (data-42).
- The command to renumber gives an unreleased record the next free ID and updates all references; it refuses released records (data-43).
- Validation reports duplicate decision IDs, a file name that does not match the ID, missing header keys and a decision referenced by a rule that does not exist (data-44).
- Every `decisions/index.md` is a generated table with the columns ID, Title, Status and Version, and validation reports a stale index (data-45).
- An inbox file written by a skill, agent or script starts with a header with the keys `source`, `date`, `kind` and `areas`; a file without a header is treated as a human note dated by its modification date (data-47).
- Every question has the heading `## Q<n> [<area>] <title>` and a mandatory `Select` of `one`, `many` or `text`, a context, evidence, options (one per line, keys `a` to `z`, at most 26), a suggested answer and an answer line (data-50).
- A question of kind `text` has no options list (data-51).
- The answer grammar accepts one key for `one`, comma-separated keys or `none` for `many`, single-line text for `text`, `other: <text>` for `one` and `many`, and for every kind an empty answer (unanswered), `skip` and `drop`; anything else is invalid and treated as unanswered (data-52).
- The inbox is empty when it contains no file other than the archive folder, the generated status file and a blank `requests.md` (data-53).
- The inbox status document has the state `needs-user` when a question is unanswered or invalid, otherwise `needs-resolve` when answered questions, unprocessed items or a pending `requests.md` exist, otherwise `empty` when the inbox is empty, otherwise `idle` (data-54).
- Each question in the inbox status has the answer state unanswered, answered, invalid, skipped or dropped, and an answer command with a placeholder to fill in (data-55).
- The inbox status file is generated, never committed, written atomically and refreshed by every command that changes the inbox (data-56).
- Validation reports duplicate question IDs, an ID higher than the question counter, a missing or invalid `Select`, options with invalid keys, a text question with options, and an inbox file with a malformed header (data-57).
- `amber.json` has the keys in the order formatVersion, projectVersion, layers, areaPaths, testPaths, testCommand, testReport, testRuleTagPattern, models, architecture, lintOnEdit, lintRules, lintCheckCommand, goldenCommand, apiExportCommand, presetSources, installedPresets, hooks, extract, rebuild, resolve and counters (data-58).
- The file is written with two-space indentation and a trailing newline, and unknown keys are preserved when a script rewrites it (data-59).
- The layers in `amber.json` match the folders under `layers/`, and validation reports a mismatch in either direction (data-60).
- Model settings accept only the aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit` (data-61).
- All paths and globs in `amber.json` are relative to the project root with forward slashes, and glob syntax supports `*`, `**`, `?` and `{a,b}` (data-62).
- All commands in `amber.json` are argument lists, never shell strings (data-63).
- The test tag pattern is a regular expression with a named group `rule`, with the default `\[(?P<rule>[a-z][a-z0-9-]*-F?[0-9]+)\]`, and a pattern that uses `_` makes scripts translate `_` to `-` in the captured ID (data-64).
- An area without an entry in the area paths owns a file when one of its path segments equals the area ID (data-65).
- The question counter is written only by the command line and holds the highest question number ever allocated (data-66).
- The blueprint's `.gitignore` consists of exactly the four lines `.state/`, `status.json`, `progress.json` and `inbox/status.json` (data-68).
- A blueprint with a lower format version needs migration, and a blueprint with a higher format version makes every skill stop with 'update the plugin' and every hook do nothing (data-71).
- `.amber/README.md` has at most 150 lines, and validation warns above that (data-72).
- The rulebook has a managed block between `<!-- amber:managed:start version=1 -->` and `<!-- amber:managed:end -->`, a generated block between `<!-- amber:generated:start -->` and `<!-- amber:generated:end -->` listing the areas and layers, and a project-specific section that the plugin never touches (data-73).
- The managed block is replaced as a whole by migration, and the generated block is rewritten by the index command (data-74).
- The managed block contains: what the blueprint is, the precedence rule, the litmus test, the routing procedure, the feature workflow, how to record decisions, fixed requirements, the inbox rule, the ban on committing and pushing, the test tagging convention, the unchanged-blueprint phrase, the workflow threshold, the architecture triggers, the audit event rule and the rationale rule (data-76).
- An audit event is the file `E<nnnnn>-<kind>-<short-title>.md` with the kind feature, feature-change, baseline, architecture or rebuild; event files are immutable and their IDs are allocated only by the command line (data-77).
- An event header has exactly the keys Kind, Date, Source, Areas, Rules, Decisions, Comparison and Relates to in this order, and unused keys hold `—` (data-78).
- A feature event has the sections Summary, Business reason, Requirements, Readiness, Derived rules and Assumptions; an architecture event has Question, Result and Why and is generated, not written by a model (data-79).
- Each requirement has the permanent ID `<event-id>.R<n>`, one sentence, an optional reason, the source lines and the implementing rules (data-80).
- An event never contains the user's wording: the command refuses a summary or requirement that equals a source line after normalization or shares a run of eight or more consecutive words with it, while literal values in backticks are ignored for this check (data-81).
- Source files given for an event are used only for checks and line references and are never copied (data-82).
- Creating an event refuses unknown rule or decision IDs, line numbers that do not exist in the source, a requirement without rules unless it is out of scope, a new rule that no requirement maps to, and a feature-change without a related event (data-83).
- Creating an event freezes the current rule texts in its Derived rules and regenerates the audit index (data-84).
- The audit index lists features, architecture decisions, baselines and rebuilds sorted by ID, contains no timestamps and no user wording, and names the non-removed behavior rules that no event mentions (data-85).
- Validation reports an event that does not match its format, a duplicate event ID, an event that names a missing rule, decision, comparison or related event, and an architecture comparison without an event (data-86).
- A comparison whose result names a winner without a decision record, and a decision that links a missing comparison, are validation errors (data-87).
- The command to add an area creates the folder with the standard files, adds the overview row with placeholders and refreshes the generated files (data-88).
- The command to add a layer creates the folder with the standard files, registers it in `amber.json` and refreshes the generated block of the rulebook (data-89).
- The index command regenerates every decision index, the audit index files and the generated block of the rulebook, and nothing else (data-90).
- A golden case is a folder under `examples/` with a `case.json` that has a description, the rules it covers, optionally an input and an expected file, a compare mode of `bytes` (default), `text` or `json`, and free-form arguments (data-91).
- Validation reports a golden case with an invalid `case.json` or one that names missing files (data-92).
- The header `source` is one of human, extract, review, rebuild, presets, migrate, resolve, hook, implement, architect or external, and `kind` is one of note, feature, finding, question or report (data-93).
- `requests.md` has exactly the content: the heading `# Requests`, a blank line and the comment `<!-- Write new features, changes or corrections below this line, in your own words.`, ` Several wishes are fine. Then run /sdd-amber:resolve.`, ` This file is emptied again once its content has been taken over. -->` (data-F2).
- Question IDs are `Q<n>`, unique for the whole lifetime of the blueprint (data-F3).
- Decision IDs have five digits (`D00001`), audit events `E00001` with requirements `E00001.R1`, and comparisons `A00001`; beyond 99999 the number simply gets longer (data-F4).
- The audit trail records feature requests as summary and requirements, never verbatim (data-F5).

#### Build the extract area

- Only messages typed by the human are extracted from session history; tool results, subagent conversations and generated content are skipped (extract-8).
- Extracted messages are written to `.amber/.state/history/`, never to the inbox, in files no larger than the configured chunk size (extract-9).
- Values that look like credentials (long random tokens, `key=`, `token=` or `password=` assignments, private-key blocks) are masked in extracted history (extract-10).
- The extractor never copies credentials into findings (extract-11).
- Every extracted message keeps its session date, and messages longer than 4,000 characters are cut (extract-12).
- The transcript of a session is located by an explicit transcript path first, then by searching for the session ID in all project folders, and only then by the documented encoding of the project path (extract-13).
- Records that cannot be interpreted are skipped and counted; when nothing can be interpreted, the command reports an unknown format with exit code 3 and extraction continues without this source (extract-14).
- The file list comes from the repository's tracked files when the project is a git repository, otherwise from a directory walk (extract-16).
- Binary files, files larger than 1 MB, lock files, dependency and build folders, `.amber/` and the files matching the configured exclude patterns are never inventoried (extract-17).
- Files are grouped into chunks of at most the configured chunk size (default 50,000 estimated tokens); a single larger file becomes several chunks by line range (extract-18).
- The chunk plan is written to `inbox/extract-plan.md` as a table with chunk ID, files, estimated tokens, likely area, status and content hash (extract-19).
- After each agent the chunk is marked done or failed in the plan (extract-23).
- Extracting for one area processes only the chunks whose likely area is that area (extract-25).
- A later run keeps done chunks whose content hash is unchanged and processes only new, changed, todo and failed chunks (extract-26).

#### Build the hooks area

- Every hook does nothing, silently and with exit code 0, when no blueprint exists (hooks-1).
- A hook does nothing when Python is missing, the blueprint's format version is higher than supported, `amber.json` is malformed, or an internal error occurs; an internal error may exit with code 1 and a message on stderr (hooks-2).
- No hook ever exits with code 2; hooks block only through their JSON output (hooks-3).
- Each hook's behavior can be switched off in `amber.json` under `hooks` (`sessionStart`, `stopCheck`, `testGuard`), and a missing key means on (hooks-5).
- The blueprint is found starting from the `cwd` field of the hook input, falling back to the project directory variable (hooks-6).
- Hooks normalize all paths from backslashes to forward slashes before comparing, and compare case-insensitively on Windows (hooks-7).
- Any text a hook adds to the context or as feedback is cut to 9,000 characters with a suffix that tells the reader to run `sdd-amber status` (hooks-8).
- The launcher finds a Python interpreter by trying `python3`, `python` and, on Windows, `py -3`, in this order, and accepts the first that reports version 3.9 or newer (hooks-10).
- The launcher starts the program with the plugin's script folder on the module path, without writing bytecode into the plugin directory, and with UTF-8 input and output (hooks-11).
- Without a suitable interpreter, a normal subcommand prints one line to stderr ('sdd-amber needs Python 3.9 or newer on PATH') and exits with code 2 (hooks-12).
- Without a suitable interpreter, a hook subcommand exits with code 0 and no output, except the session-start hook, which prints the same line to stdout once (hooks-13).
- Before starting Python, a hook exits with code 0 immediately when no blueprint is found walking up from the project directory or the current directory (hooks-14).
- The guard exits immediately without starting Python when the tool is `Read`, `Grep`, `Glob` or `Bash` and no rebuild state, implement state, test lock exists and the hook input does not contain the text `amber-` (hooks-15).
- A launcher for `cmd.exe` and PowerShell exists next to the shell launcher and behaves the same way (hooks-16).
- The shell launcher starts with a shebang line (hooks-17).
- The session-start hook prints at most one line of plain text, and nothing when there is nothing to report (hooks-18).
- The session-start hook deletes edit logs older than 7 days and regenerates the inbox status file and the project status file (hooks-20).
- After `Write`, `Edit`, `MultiEdit` and `NotebookEdit`, the hook appends the edited file's project-relative path to the session's edit log; files outside the project root are ignored (hooks-21).
- When the edited file lies under `.amber/inbox/`, the inbox status file is regenerated (hooks-22).
- Linting runs only when lint on edit is on, the commands are trusted, and the file lies inside the project root, outside `.amber/`, and matches a lint rule; the first matching rule is used (hooks-23).
- Linting runs the rule's format command and then its lint command, each limited to 60 seconds and without a shell (hooks-24).
- When the linter exits non-zero, the hook blocks with the linter output cut to 4,000 characters, keeping the beginning (hooks-25).
- When the formatter changed the file, the feedback says the file was reformatted and must be read again (hooks-26).
- From the fourth consecutive lint failure on the same file the hook stops blocking and adds a note to stop retrying and record the problem in the inbox; a successful lint resets the counter (hooks-27).
- A missing lint tool is reported once per session as a note, not as a lint failure (hooks-28).
- The stop check allows the stop when no blueprint exists, the stop check is switched off, or the format version is too new (hooks-29).
- While a run is running and has made progress since the previous block (or there was no previous block in this turn), the stop check blocks with a message to continue the loop with the run's next command, also when the stop hook is already active (hooks-30).
- The blueprint check below is skipped while a run is running (hooks-32).
- Outside a run, the stop check allows the stop when the stop hook is already active, which limits reminders to one per user turn (hooks-33).
- The stop check allows the stop when the session's edit log is empty (hooks-34).
- When the last assistant message contains `Blueprint unchanged:`, the stop check clears the edit log and allows the stop (hooks-35).
- Logged files are mapped to areas through the configured area paths or, without an entry, through a path segment equal to the area ID; test files, files under `docs/` and files that belong to no area are ignored (hooks-36).
- An area counts as covered when the log contains a path under its behavior folder or any path under the inbox (hooks-37).
- The edit log is cleared after each evaluation, so the same edits never cause a second reminder (hooks-39).
- The stop check blocks only when an edited area is not covered or planned or origin-less rules were collected, and its feedback names the areas and rule IDs and tells Claude how to proceed (update the spec, say 'Blueprint unchanged: <reason>', promote the rules, or record the request) (hooks-40).
- The stop check neither runs tests nor reads git (hooks-41).
- Edits made through shell commands are not in the edit log; the documentation states this limitation (hooks-42).
- The guard is registered for `Write`, `Edit`, `MultiEdit`, `NotebookEdit`, `Read`, `Grep`, `Glob` and `Bash`, denies with a reason that says what is protected and what to do instead, and prints nothing when it has no objection (hooks-43).
- The guard never allows anything; it never bypasses the user's permission settings (hooks-44).
- When `.amber/.lock-tests` exists and the test guard is on, writes to locked files are denied; each line of the file is a path or glob, and an empty file locks everything under the test paths (hooks-47).
- The user can lock all tests manually and unlock them again, and unlocking is refused while a rebuild is in progress (hooks-48).
- An agent is recognized when the part of `agent_type` after the last `:` starts with `amber-`, and both the namespaced and the bare form work; agent-specific rules apply only when a subagent identifier is present (hooks-49).
- The extractor and the reviewer may write only under `.amber/inbox/` (hooks-50).
- The judge may write only `.amber/layers/tech/comparisons/A*/scores-*.json` (hooks-51).
- The verifier may write only under `.amber/inbox/` and `.amber/rebuild-verdicts.json` (hooks-52).
- The resolver and the architect may write anywhere under `.amber/` except script-owned files, and nothing outside it (hooks-53).
- The test writer may write only under the test paths and `.amber/inbox/`, and never to locked files (hooks-54).
- Git write operations in shell commands are denied for all plugin agents (hooks-56).
- While a rebuild or implement run is running, writes by the main conversation and by any agent that is not a plugin agent are denied everywhere except `.amber/inbox/`, with the reason that only the agent named by the next-step command writes during a run (hooks-57).
- From the end of the skeleton step on, writes to `.amber/amber.json` and the protected paths are denied for everyone (hooks-58).
- During a rebuild, reading the source path is denied for everyone except the architect when old code is reference-only, and for everyone when it is none; writes under the source path are always denied; git write operations are denied for everyone (hooks-59).
- A shell command is denied when it contains a git write operation where those are denied, when it names a protected path and contains a writing construct (`>`, `>>`, `tee`, `sed -i`, `rm`, `mv`, `cp`, `truncate`, `install`), or when it names the source path while reading it is denied (hooks-60).
- The documentation states plainly that shell commands can be analysed only approximately and that fingerprint and hash checks catch what the guard cannot see (hooks-61).
- Writes are always denied to `.amber/.guard-canary`, `.amber/.state/**` (except the two exceptions below), `.amber/rebuild-state.json`, `.amber/rebuild-progress.md`, `.amber/.lock-tests`, `.amber/inbox/status.json`, `.amber/status.json`, `.amber/progress.json`, `.amber/audit/**` and every `decisions/index.md`, with a reason naming the command to use instead (hooks-62).
- The prompt source of `audit new` (`.amber/.state/audit-draft-source.md`) may be written by the main conversation and by the resolver, but never by other agents and never while a run is running (hooks-63).
- The resolver's work files under `.amber/.state/work/` may be written by the main conversation and by the resolver, and by no other agent (hooks-64).
- The implementer may write the project and `.amber/inbox/`, but not the test paths, locked files or the rest of `.amber/`; it may write the protected paths only while a rebuild is running whose skeleton step is not finished (hooks-70).
- The plugin registers exactly four hooks: `SessionStart` (timeout 10), `PreToolUse` with the matcher `Write|Edit|MultiEdit|NotebookEdit|Read|Grep|Glob|Bash` (timeout 10), `PostToolUse` with the matcher `Write|Edit|MultiEdit|NotebookEdit` (timeout 150) and `Stop` (timeout 10); each runs `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber" hook <name>` with `session-start`, `pre-tool`, `post-edit` and `stop`, and the file starts with the description `sdd-amber: keeps the blueprint in step with the code and protects tests during a rebuild.` (hooks-F1).
- A change without blueprint impact is announced by the exact phrase `Blueprint unchanged: <reason>` at the end of Claude's answer (hooks-F3).
- The guard denies in the format `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "…"}}` and the other hooks block in the format `{"decision": "block", "reason": "…"}` (hooks-F4).

#### Build the implement area

- A run starts only when validation passes, the project commands are trusted, no rebuild is in progress, no unanswered question concerns a rule in scope, and a test command is configured or can be chosen by the run (rule implement-21) (implement-1).
- A run starts only when every rule in scope belongs to a feature event whose readiness check passed; rules planned directly by a prompt are accepted (implement-2).
- Without arguments the scope is all planned rules of ready features; the arguments `--area`, `--feature` and a list of rule IDs narrow it (implement-3).
- The areas are ordered by dependency and the run state is written to `.amber/.state/implement-state.json` (implement-4).
- Starting without arguments resumes an existing paused run (implement-5).
- A failed precondition stops the start with a clear message and changes nothing (implement-6).
- For each area the tests are written first and the red gate requires that every rule in scope has a tagged test, that none of these tests passes and that no previously passing tagged test fails (implement-7).
- After the red gate the new test files are added to `.lock-tests` (implement-8).
- The green gate requires that all tagged tests of the rules in scope pass, that nothing regressed and that locked test files are unchanged (implement-9).
- The promote step sets only rules with green tests to implemented, using the same promotion as a manual change (implement-10).
- After all areas the documentation is updated according to the documentation layer, the gate requires tests still green, and the run's lock entries are removed before the run is set to done (implement-11).
- During a run the skill asks no question; when an agent meets a point the rules do not settle, it chooses the reading closest to the rule text, records it in `inbox/implement-assumption-<date>.md` and continues (implement-12).
- After the configured number of failed attempts in an area, the area is marked blocked, its rules stay planned, an inbox item explains why, and the run continues with the next area (implement-13).
- The run can be paused, resumed and aborted from the command line; abort ends the run, removes this run's lock entries and leaves all rules as they are (implement-14).
- The run's progress is written to `.amber/progress.json` as described for runs in general (implement-16).
- The final summary lists the rules now implemented, blocked areas, the assumptions written and the features whose status changed (implement-17).
- If the session ends before the run is done, starting the skill without arguments resumes the run from its state file (implement-18).

#### Build the init area

- In a project without a blueprint, `/sdd-amber:init` creates `.amber/` with `README.md`, `amber.json`, `.gitignore`, `behavior/overview.md`, the standard areas `data`, `api` and `integrations`, the six layers `design`, `tech`, `copy`, `operations`, `docs` and `linting`, and an `inbox/` that contains only `requests.md` (init-1).
- A newly created `amber.json` holds format version 1, project version `0.0.0` and the six default layers (init-2).
- A newly created `requests.md` contains exactly the template text and no example wishes (init-3).
- A newly created `.amber/README.md` contains the current rulebook and lists the areas and layers that exist (init-4).
- The skill never overwrites an existing file in `.amber/` (init-6).
- Each created area has a `spec.md`, a `decisions/` folder with an index, and a row in `behavior/overview.md` (init-10).
- The skill detects languages, the test command, test paths, JUnit report options and lint tools from project files (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pom.xml`, `build.gradle`, `Makefile`) and shows the result before storing it (init-11).
- Detection never runs any detected command (init-12).
- When the folder structure makes it obvious, the skill proposes source path patterns per area (init-14).
- The skill adds one reference block to `CLAUDE.md` that imports the rulebook, and one plain reference block to `AGENTS.md`, creating the files when they do not exist (init-16).
- Running the skill again leaves exactly one reference block in each file (init-17).
- When `CLAUDE.md` contains the line `@AGENTS.md`, both files still receive their block, and the block with the import is the one in `CLAUDE.md` (init-18).
- When one of the two files is a symbolic link to the other, the block is written once, in the `CLAUDE.md` form (init-19).
- When `.amber/` already exists, the skill overwrites nothing, validates the blueprint, reports what is missing (standard folders, files, reference blocks, `.gitignore`) and adds exactly those without asking (init-20).
- The repair mode adds missing standard files only, including a missing `requests.md`, and never changes an existing file (init-21).
- Running the skill twice in a row leaves every file unchanged (init-22).

#### Build the presets area

- The list of presets combines three sources in this order: user presets in `~/.amber/presets/`, team presets from the local directories named in `presetSources`, and the presets shipped with the plugin (presets-1).
- When the same preset name exists in several sources, the first source in that order is used and the others are shown as shadowed (presets-2).
- The plugin never clones, fetches or downloads a preset (presets-3).
- The list shows for each preset its name, target layer, description, version, source and whether it is already installed, and can be printed as JSON (presets-4).
- Variants of a preset are listed under their base preset (presets-5).
- When the target layer is empty, installation writes the preset's rules into the layer, creates a decision record 'Adopted from preset <name> v<version>' with origin user, and records the preset as installed in `amber.json` (presets-7).
- When the target layer already has content, installation never overwrites or merges it and writes `inbox/preset-<name>-conflict.md` of kind question describing the differences (presets-8).
- When the same preset in the same version is already installed, installation does nothing (presets-9).
- When the same preset is installed in a different version, installation is treated like a filled layer and writes a conflict file (presets-10).
- Installing a variant while its base or another variant is installed follows the rule for a different installed version (presets-11).
- Running the skill twice with the same selection changes nothing (presets-12).
- A dry run prints what installation would do and writes nothing (presets-13).
- Setup steps and file copies never run without the user's confirmation, and the user sees the exact commands and target paths first (presets-14).
- Setup commands are stored as argument lists, never as shell strings (presets-15).
- A preset never overwrites an existing project file; a conflicting file is reported and skipped (presets-16).
- Settings a preset adds to `amber.json` replace only top-level keys, and existing values are shown to the user before they are replaced (presets-17).
- When a preset's setup depends on the project language, the steps are chosen by the detected language (presets-18).
- A preset without the required fields `name`, `layer`, `version` (semantic version) and `description` is rejected with a message naming the missing field (presets-19).
- The skill can be run at any time, not only directly after `init` (presets-20).
- The plugin ships the presets `docs-split` for the layer `docs` and `linting` for the layer `linting` (presets-21).
- Linting tools are installed as project dev dependencies of the language's package manager, never globally (presets-24).

#### Build the rebuild area

- The rebuild's current step, attempts and status are held in `.amber/rebuild-state.json`; only the command line moves the state (rebuild-1).
- The skill loop only asks for the next step, starts the named agent with the named model, and asks the command line to advance (rebuild-2).
- The first request for the next step creates the state from `rebuild.md` (rebuild-4).
- A rebuild that is interrupted is resumed by starting the skill again in the target directory and continues at the recorded step (rebuild-5).
- When a step's gate fails, the failure output is handed to the agent in the next attempt and the attempt counter increases (rebuild-7).
- After the configured number of failed attempts (default 3) a step is blocked (rebuild-8).
- A blocked code-green step leaves that area's remaining items unchecked and the run continues with the next area; any other blocked step stops the run with status blocked (rebuild-9).
- Restarting after a blocked stop resumes at the blocked step with the attempt counter reset (rebuild-10).
- The rebuild can be paused and resumed from the command line (rebuild-11).
- The rebuild asks no question except at the optional pause after architecture (rebuild-12).
- The setup step generates `rebuild-progress.md` listing every rule and fixed requirement of every area in build order, every API operation, every golden case and every rule of layers kept, each with an empty checkbox and its check type (rebuild-13).
- In the setup step a self-test asks to write `.amber/.guard-canary`; the setup gate fails and the run stops with an explanation when that file exists afterwards (rebuild-14).
- The setup gate also requires that validation passes and `rebuild.md` is complete (rebuild-15).
- The architecture variants comparison runs when the technology layer is set to free, and otherwise only when filling a gap meets an architecture trigger (rebuild-16).
- The architecture step writes technology rules and decision records into the technology layer, rewrites free layers to the new truth (old rules removed, old decisions superseded, nothing deleted) and sets paths, test and lint settings, a JUnit test report and the protected test-configuration files in `amber.json` (rebuild-17).
- The architecture gate requires at least one non-removed technology rule, the settings above, and passing validation; on passing, command trust is recorded for the new commands (rebuild-18).
- The skeleton gate requires that running the test command produces a parseable JUnit report at the configured path, ignoring the exit code; on passing, hashes of the protected files and the test-related settings are stored and protected from then on (rebuild-20).
- The tests-red gate requires every non-removed rule and fixed requirement of the area that is verified by tests to have at least one tagged test (rebuild-21).
- The tests-red gate requires that no tagged test of the area is reported as passed after the test run, where a failing, erroring or build-failing test counts as red (rebuild-22).
- The tests-red gate requires that no tagged test of an earlier area that passed before fails now (rebuild-23).
- On passing the red gate, a hash of every test file of the area is stored and the files are appended to `.lock-tests` (rebuild-24).
- The code-green gate requires that all tagged tests of the area pass, that no previously passing tagged test fails, and that the hashes of locked test files and protected files are unchanged (rebuild-25).
- A rule's checkbox is ticked only by the command line when all tests tagged with the rule pass, and then the rule's original status is restored in its spec (rebuild-26).
- When the implementer believes a test is wrong, it writes `inbox/rebuild-test-doubt-<area>.md` and moves on without changing the test (rebuild-27).
- The refactor gate requires all previously ticked tests to pass, unchanged hashes, and success of the project-wide lint command if configured (rebuild-28).
- A rebuild always uses precise test results (rebuild-29).
- The verifier checks every rule verified by review, every rule of kept layers and every fixed requirement and writes a verdict of pass, fail or unverified with a one-line reason and evidence per item (rebuild-30).
- The verification step runs these hard checks: all rules verified by tests have passing tests; test hashes are unchanged since each area's red phase; protected test configuration is unchanged; the API contract matches the exposed API; golden cases produce the expected outputs; every fixed requirement has a passing test or a pass verdict; review verdicts; open test-doubt items and blocked areas; and the source's open inbox items when `inbox-override` is yes (rebuild-31).
- The verification result is passed when every item is checked and passes, passed-with-unverified when nothing failed but some items could not be checked mechanically, and failed when at least one item fails; the first line of the report states it (rebuild-32).
- A failed verification counts as a failed attempt, and the implementer receives the list of failures for a repair before verification runs again (rebuild-33).
- The documentation and review steps start only after a verification result of passed or passed-with-unverified (rebuild-34).
- The documentation step generates the documentation and the root `README.md` according to the documentation layer and always writes `inbox/rebuild-assumptions-<date>.md`; its gate requires that file, the `README.md`, passing tests and unchanged hashes (rebuild-36).
- When the rebuild finishes the command line creates a rebuild audit event with source path and version, layer choices, models, verification result and a link to the report, sets the status to done and removes `.lock-tests` (rebuild-38).
- The state, progress and verdict files of a finished rebuild stay as a record, and the clean command moves them to the archive (rebuild-39).
- `.amber/progress.json` is written atomically by the command line at every state change of a run: start, next, advance, pause, resume and abort, and when the stop hook pauses a run (rebuild-41).
- The phase list has the same fixed phase IDs and order in every project, and phases a run does not use are listed as skipped (rebuild-42).
- Percentages are whole numbers from 0 to 100 computed from finished steps and from completed rules in scope (rebuild-44).
- Step durations are measured between starting and finishing a step in whole seconds and exclude time spent paused (rebuild-45).
- The estimate of remaining time is the number of remaining steps times the median duration of finished steps of the same phase, from this run or from earlier runs of the project, with a confidence of low, medium or high; without any basis the estimate is null (rebuild-46).
- A run is reported as stalled by the status command when it is running but its last update is older than the longest step duration plus 15 minutes (rebuild-47).
- For more than 2,000 rules the list of rules is omitted from the file and marked as omitted, while the counts remain (rebuild-48).
- A rebuild is not finished while any check fails, regardless of what the model claims (rebuild-F2).
- The phase IDs of `progress.json` are exactly: setup, arch-variants, arch-judge, architecture, pause, skeleton, red, green, promote, refactor, verify, review, docs, done (rebuild-F3).

#### Build the release area

- Added changes are the rules whose `Since` is unreleased (release-1).
- Removed changes are the rules removed by a decision whose version is unreleased (release-2).
- Changed, deprecated and security changes come from the decisions whose version is unreleased, classified by the model from the decision text (release-3).
- Rules that are still planned are not part of a release (release-4).
- When the blueprint has validation errors, the release stops (release-5).
- The proposed bump is major when a non-removed rule or fixed requirement in `api` or `integrations` was removed or replaced, or a contract file changed incompatibly (release-6).
- The proposed bump is minor when new rules became implemented (release-7).
- While the version is below 1.0.0, breaking changes raise the minor version, and the first release is proposed as 0.1.0 (release-9).
- Entries are written in user language from the rule texts, with the rule IDs in parentheses, and rules belonging to a feature event are grouped under the feature's title (release-12).
- Applying a version replaces `unreleased` in the `Since` column of the affected rules and the `Version` line of the affected decisions, regenerates the indexes and updates the project version in `amber.json` (release-13).

#### Build the resolve area

- At the start of every round, a pending `requests.md` is moved into a new inbox note `request-<date>-<n>.md` of source human and kind note with the text unchanged, and `requests.md` is reset to the template (resolve-1).
- `requests.md` is pending when its content differs from the template after normalizing whitespace, and blank otherwise (resolve-2).
- Taking over a blank `requests.md` changes nothing, and a missing `requests.md` is recreated from the template (resolve-3).
- A blank `requests.md` does not make the inbox non-empty (resolve-4).
- New questions are written with a placeholder number and receive their final number from the command `inbox number` right after (resolve-9).
- Question numbers are unique for the whole lifetime of the blueprint and are never reused, also not after archiving (resolve-10).
- Question numbers are allocated only from the blueprint's question counter (resolve-11).
- All rules for existing behavior taken over from extraction in one round are listed in one baseline event (resolve-20).
- Answered questions are removed from `questions.md` and moved to the archive; inbox files whose items are all resolved are moved to `inbox/archive/<date>/`; `questions.md` itself is archived when no question is left (resolve-22).
- Unanswered questions and questions answered with `skip` stay in `questions.md` (resolve-23).
- A question answered with `drop` discards its underlying items without changing the blueprint (resolve-24).
- Nothing in `inbox/archive/` is read by any skill, agent or script (resolve-25).
- Applying a feature writes its rules as planned, creates decision records where a choice was made and creates a feature event with a fresh summary; the user's wording is not copied (resolve-37).
- A note that changes an earlier feature produces a feature-change event that names the earlier event (resolve-38).
- The answer command validates an answer against the question's kind and options, writes the answer line atomically and refreshes the inbox status; an unknown ID or invalid answer changes nothing and exits with code 1 (resolve-41).
- One call of the answer command can answer several questions, including many-choice questions with several keys (resolve-42).
- The command to add a note from outside creates an inbox note with a correct header, uses `external` as source unless another is given, and returns the note's reference (resolve-43).
- The inbox status command exits with 0 when the inbox is empty or idle, 10 when the user has to answer questions, 11 when `resolve` should run, and 2 when it could not run (resolve-44).
- The archive command moves given files to `inbox/archive/<date>/` and moves answered questions out of `questions.md` (resolve-45).

#### Build the review area

- The review checks compliance with technology decisions and fixed requirements, readability, security issues, error handling and the consistency of code with the specs (review-5).

#### Build the status area

- The skill runs only the `status` command and shows its output unchanged, without further reading (status-1).
- Without an area argument, only the summary table and the list of problems are printed; with `--area <name>` the details of that area are printed (status-3).
- The command can print the same information as JSON (status-4).
- The command never changes any blueprint file except the generated `status.json` (status-5).
- The command that only rewrites `status.json` changes no other file (status-6).
- For every area the status shows the number of rules per status and the number of rules that are verified by review only (status-7).
- The status lists the non-removed rules marked for tests that have no tagged test (status-8).
- The status lists tests that reference unknown rule IDs (status-9).
- The status lists rules marked implemented or shortcut whose tests fail, but only when asked to run the tests and the test command is trusted; in precise mode per rule, in coarse mode as one overall result (status-10).
- The status says which test result mode is active and recommends a test report when only the coarse mode is possible (status-11).
- The status lists superseded decisions that non-removed rules still reference (status-12).
- The status counts per area the rules without a rationale entry and the rules whose reason is not stated (status-13).
- The status warns about spec files longer than 300 lines (status-14).
- The status shows features by computed status (done, partial, planned, dropped) and lists the features that are not done (status-15).
- The status shows the number of architecture decisions, the rules without origin, the open inbox items and the unanswered questions (status-16).
- When area paths are configured, the status lists changed files that belong to no area (status-17).
- The status shows validation errors, the format version, the command trust state, a rebuild or implement run in progress, and the number of implement assumptions (status-18).
- The audit status command prints all features with their computed status, can restrict the output to features that are not done, and can print the live index as JSON (status-20).
- The status of a feature is never stored; it is computed from the current status of the rules of its event and of every feature-change event that relates to it (status-22).
- A feature is done when every non-removed rule is implemented or shortcut, partial when at least one but not all are, planned when none is, and dropped when every rule is removed or a feature-change event drops it (status-23).
- A done feature with at least one shortcut rule is reported as done with shortcuts (status-24).

#### README names only the commands users enter

- The root `README.md` is short: what the plugin is and which problem it solves, requirements, installation, a short quick start for a new project, an existing project and a rebuild, the skills a user has to type with one line each, one sentence on the skills that run by themselves, and links into the three indexes (docs-16).

#### Charts and coverage guide in the documentation

- Documentation keeps sentences short and uses concrete examples; flows with phases, loops or skills that start each other are shown as Mermaid flowcharts, while folder trees and data layouts stay plain text (docs-17).
- In the root `README.md` the quick starts for a new and for an existing project each have a left-to-right Mermaid diagram of their steps (docs-18).
- The integration documentation has a page that shows how another system finds out which requirements are covered by rules, built and proven by tests (docs-19).
- The quick start for a rebuild in the root `README.md` has a left-to-right Mermaid diagram too, and all diagrams name skills by their short name, for example `init`, without the prefix `/sdd-amber:` (docs-20).

### Changed

- A feature counts as not ready only when its readiness check says so explicitly (implement-20; D00106).
- `implement` chooses a missing test command itself and no longer runs a guard self-test before every start (implement-21; D00107).
- `resolve`, `extract` and `release` no longer ask in the conversation; open questions go to the inbox (resolve-50; D00111).
- A rebuild moves through one export folder and one import folder (rebuild-config-20; D00121).
- A rebuild runs through to the finished software; the pause after the architecture is off by default (rebuild-52; D00124).
- Findings from an extraction are decided without asking the user (resolve-51; D00129).

### Removed

- The header `source` is one of human, extract, review, rebuild, presets, migrate, resolve or hook, and `kind` is one of note, feature, finding, question or report (data-48).
- Before reading session history the skill explains that the folder lies outside the project and asks for consent; the argument `--no-history` skips this source without asking (extract-7).
- The skill proposes areas and creates the confirmed ones that do not exist yet (extract-20).
- Before starting agents the skill tells the user the number of chunks, the estimated input tokens and the model, and asks for confirmation when there are more than 20 chunks (extract-24).
- Writes are always denied to `.amber/.guard-canary`, `.amber/.state/**`, `.amber/rebuild-state.json`, `.amber/rebuild-progress.md`, `.amber/.lock-tests`, `.amber/inbox/status.json`, `.amber/status.json`, `.amber/progress.json`, `.amber/audit/**` and every `decisions/index.md`, with a reason naming the command to use instead (hooks-46).
- For a new project the skill asks for a one-paragraph project description as a plain question, unless the description is given as the skill argument (init-7).
- For an existing codebase the skill summarizes the repository (languages, size, top-level structure) and reads the root `README.md` instead of asking for a description (init-8).
- The skill proposes between three and eight initial areas, each with a one-line description and keywords, and creates only the areas the user confirmed (init-9).
- When detection is unsure, the skill asks the user and stores only the confirmed values in `amber.json` (init-13).
- Command trust is recorded only after the user has seen and confirmed the commands (init-15).
- When the blueprint's format version is lower, every skill except `migrate` and `status` stops and points to `/sdd-amber:migrate` (migrate-6).
- The session start line mentions an outdated format (migrate-9).
- The skill asks for each layer whether it is kept or set free (rebuild-config-5).
- The skill asks for the model per phase (architect, judge, tests, implement, verify, review) and offers the aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit` (rebuild-config-7).
- The skill asks whether to pause after the architecture step and whether to run a review at the end (rebuild-config-10).
- The user can confirm or change the proposed version, or give it as the skill argument (release-10).
- Items classified intended with evidence are bundled into one many-choice question per area, with one option per rule, all suggested; bundles of more than 26 rules are split (resolve-12).
- Rules that are not ticked in a bundle become individual questions in the next round (resolve-13).
- Individual questions are written only for unclear and suspicious items, contradictions between items, preset conflicts and human notes that leave something open (resolve-14).
- Where the interactive question tool is suitable the skill uses it for quick multiple-choice questions and writes the answers into `questions.md` itself; in a non-interactive run it reads the answers file (resolve-17).
- A question is always written when a wish allows several readings with different behavior, contradicts an existing rule, fixed requirement or user decision, changes persisted data or a contract incompatibly, or needs a literal wording that is missing (resolve-31).
- The root `README.md` is short: what the plugin is and which problem it solves, requirements, installation, a short quick start for a new and for an existing project, the skills with one line each, and links into the three indexes (docs-3).
- Documentation uses ASCII diagrams and concrete examples and keeps sentences short (docs-14).

### Security

- The five project commands run without a shell and only while they match the trusted version (api-18; D00016).
- One guard hook enforces the write and read restrictions; it only denies and never allows (hooks-43; D00020).
- The guard judges shell commands by the files they write, on a best-effort basis (hooks-60; D00094).
- The guard also compares paths after resolving symbolic links and junctions (hooks-65; D00105).
