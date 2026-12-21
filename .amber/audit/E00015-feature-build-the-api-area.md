# E00015 – Build the api area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: api
- Rules: api-1, api-2, api-3, api-4, api-5, api-6, api-7, api-8, api-9, api-10, api-11, api-12, api-13, api-14, api-15, api-16, api-17, api-18, api-19, api-20, api-21, api-22, api-23, api-24, api-25, api-26, api-27, api-28, api-29, api-30, api-31, api-32, api-33, api-34, api-35, api-36, api-37, api-38, api-39, api-40, api-41, api-42, api-43, api-44, api-45, api-46, api-47, api-48, api-49, api-50, api-51, api-52, api-53, api-54, api-55, api-56, api-57, api-58, api-59, api-60, api-61, api-62, api-63
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the api area of the plugin: everything the plugin offers to callers: the `sdd-amber` command-line program (commands, flags, exit codes, JSON output, error documents), the machine interface for other systems (generated JSON files, references, schemas, headless skills), and the input and output contract of the hooks.

## Business reason
Callers, scripts and permission rules need one stable program with predictable behavior. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00015.R1 | All plugin functions are subcommands of one program named `sdd-amber`. | see business reason | prompt | api-1 |
| E00015.R2 | Every subcommand prints human-readable output by default and offers `--json` for machine-readable output; hook subcommands speak the hook protocol instead. | see business reason | prompt | api-2 |
| E00015.R3 | No subcommand uses the network or performs a git write operation. | see business reason | prompt | api-3 |
| E00015.R4 | Files are written atomically, as UTF-8, keeping the line-ending style of an existing file. | see business reason | prompt | api-4 |
| E00015.R5 | A subcommand that changes blueprint files prints the list of changed files. | see business reason | prompt | api-5 |
| E00015.R6 | Every subcommand that changes the blueprint appends one line to the local change log with the time, command, skill, changed references and result. | see business reason | prompt | api-6 |
| E00015.R7 | The change log is rotated at 5 MB and the old part receives a numeric suffix. | see business reason | prompt | api-7 |
| E00015.R8 | A check ends with pass (exit code 0), fail (exit code 1, also for validation errors) or unverified (exit code 3). | see business reason | prompt | api-8 |
| E00015.R9 | A check that could not be performed (no adapter configured, YAML not readable, command not trusted) is reported as unverified and never as passed. | see business reason | prompt | api-9 |
| E00015.R10 | Exit code 2 means the command could not run at all: wrong arguments, no blueprint or no Python version. | see business reason | prompt | api-10 |
| E00015.R11 | The inbox status command additionally uses the exit codes 10 and 11. | see business reason | prompt | api-11 |
| E00015.R12 | With `--json`, a failing command still prints a document with the schema `sdd-amber/error`, schema version 1 and an error with code, message and reference. | see business reason | prompt | api-12 |
| E00015.R13 | The `preflight` command reports whether a Python interpreter and a blueprint were found, the blueprint root, the format check (ok, needs-migrate, too-new), whether the reference block with the rulebook import is present, the command trust state, the number of open inbox items and answered and unanswered questions, whether a rebuild is in progress and its step, and the models configured. | see business reason | prompt | api-13 |
| E00015.R14 | Without a blueprint every skill except `init` stops and points to `/sdd-amber:init`. | see business reason | prompt | api-14 |
| E00015.R15 | When the rulebook import is missing a skill reads `.amber/README.md` itself first; when it is present the rulebook is not read again. | see business reason | prompt | api-15 |
| E00015.R16 | Every skill ends by writing its result (skill, start, end, result, summary, changed references, questions asked, next action) to the skill's last-run file. | see business reason | prompt | api-16 |
| E00015.R17 | A skill that asks questions accepts its answers as a JSON file through `--answers <path>`. | see business reason | prompt | api-17 |
| E00015.R18 | The five project commands (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) are executed only when the SHA-256 hash of their canonical JSON equals the hash stored in `.amber/.state/trust.json`. | see business reason | prompt | api-18 |
| E00015.R19 | The trust command prints the project commands and stores their hash; with `--check` it only reports. | see business reason | prompt | api-19 |
| E00015.R20 | When the hashes differ, hooks skip the commands silently, skills stop and explain, and the session line says so. | see business reason | prompt | api-20 |
| E00015.R21 | The test command runs with the project root as working directory, without a shell, with a time limit of 30 minutes. | see business reason | prompt | api-21 |
| E00015.R22 | In precise mode the program runs the test command and reads the JUnit report; a test belongs to a rule when the tag pattern matches its name, also tried against class name plus name. | see business reason | prompt | api-22 |
| E00015.R23 | A test counts as passed only when it has no failure, error or skipped element, and a rule passes when at least one test is tagged with it and all its tagged tests passed. | see business reason | prompt | api-23 |
| E00015.R24 | When the report is missing or older than the start of the run, every test counts as not passed. | see business reason | prompt | api-24 |
| E00015.R25 | In coarse mode, the program scans the test files for rule tags and runs the test command; when it exits with 0, every rule with at least one tag passes, otherwise no rule passes. | see business reason | prompt | api-25 |
| E00015.R26 | The tag scan is also used to find rules without tests and tests with unknown rule IDs. | see business reason | prompt | api-26 |
| E00015.R27 | The promote command runs the tests and sets every given planned rule that passes to implemented with `Since: unreleased`. | see business reason | prompt | api-27 |
| E00015.R28 | A rule that does not pass stays planned and is listed with the reason (no tagged test or a failing test). | see business reason | prompt | api-28 |
| E00015.R29 | A rule verified by review is promoted only when the option `--reviewed` is given. | see business reason | prompt | api-29 |
| E00015.R30 | The promote command accepts rule IDs, a whole area or all planned rules. | see business reason | prompt | api-30 |
| E00015.R31 | The fingerprint command stores hashes of test files and protected files per area and verifies them, reporting changed, deleted and, for locked globs, added files. | see business reason | prompt | api-31 |
| E00015.R32 | The progress command ticks a rule's checkbox only when all tests tagged with the rule pass, and its verify option fails when any test item is unticked. | see business reason | prompt | api-32 |
| E00015.R33 | The API comparison compares paths, methods, parameters (name, location, required), request body, response status codes and the schemas' property names, types and required lists after resolving local references. | see business reason | prompt | api-33 |
| E00015.R34 | In the API comparison, missing or changed elements are failures, and additional paths, methods or optional properties are warnings. | see business reason | prompt | api-34 |
| E00015.R35 | The API comparison is unverified when no export command is configured, when no contract exists although `api` has rules mentioning REST, or when a YAML file cannot be read. | see business reason | prompt | api-35 |
| E00015.R36 | The golden command runs every golden case through the configured adapter and compares the output with the expected file using the case's compare mode; a case whose adapter exits non-zero fails, and without an adapter all cases are unverified. | see business reason | prompt | api-36 |
| E00015.R37 | The lock command creates an empty test lock to protect all tests and removes it again; removing is refused during a rebuild. | see business reason | prompt | api-37 |
| E00015.R38 | Every JSON document the plugin writes or prints starts with `schema` (`sdd-amber/<name>`) and `schemaVersion`, and within a schema version fields are only added, never removed or renamed. | see business reason | prompt | api-38 |
| E00015.R39 | Every JSON document and every JSON output has a JSON Schema shipped with the plugin, and the output validates against it. | see business reason | prompt | api-39 |
| E00015.R40 | JSON uses camelCase keys, ISO 8601 timestamps with offset, paths relative to the blueprint root with forward slashes, `null` for unknown, UTF-8, two-space indentation and a fixed key order. | see business reason | prompt | api-40 |
| E00015.R41 | Committed documents such as the audit index contain no timestamps, so they change only when their content changes. | see business reason | prompt | api-41 |
| E00015.R42 | The project status file holds the plugin version, the blueprint's root, format version, project version and validity, the next action, the inbox state, the rule counts, the feature counts, the runs and the last runs, only as counts, states and references to detail files. | see business reason | prompt | api-42 |
| E00015.R43 | The next action of the project status is one of none, answer-questions, run-resolve, run-implement, resume-run, fix-blocked, run-migrate, update-plugin, trust-commands or fix-validation. | see business reason | prompt | api-43 |
| E00015.R44 | Every entry is referenced by one string format: `area:`, `layer:`, `rule:`, `rationale:`, `decision:`, `event:`, `req:`, `question:`, `comparison:`, `finding:`, `golden:` and `file:` followed by the ID, and a reference object carries `ref` and, where known, `path`, `line` and `anchor`. | see business reason | prompt | api-44 |
| E00015.R45 | The command `get <ref>` resolves any reference and prints its reference, path, line, anchor, kind and parsed data, and exits with 1 for an unknown reference. | see business reason | prompt | api-45 |
| E00015.R46 | The export command prints the whole blueprint as one JSON document with all entries and all reference links in both directions. | see business reason | prompt | api-46 |
| E00015.R47 | Rules, decisions and events are never written from outside directly. | see business reason | prompt | api-47 |
| E00015.R48 | The run state files have the fixed keys schema, schemaVersion, kind, state (running, paused, blocked, done, aborted), reason, step, area, attempt, startedAt, updatedAt, scope, progress, blocked and assumptions. | see business reason | prompt | api-48 |
| E00015.R49 | The progress document has the sections run, current, percent, counts, phases, steps, rules and estimate, with the states pending, running, done, failed, blocked and skipped for phases, areas and steps, and planned, red, done and blocked for rules. | see business reason | prompt | api-49 |
| E00015.R50 | A hook reads the JSON on standard input with at least `session_id`, `cwd` and `hook_event_name`, plus `tool_name` and `tool_input` for tool events, `stop_hook_active` and `last_assistant_message` for the stop event, and `agent_id` and `agent_type` inside subagents. | see business reason | prompt | api-50 |
| E00015.R51 | A hook ends with exit code 0 and at most one JSON object on standard output, except the session-start hook, whose standard output is plain text. | see business reason | prompt | api-51 |
| E00015.R52 | A file path in a hook input is absolute and may use backslashes on Windows. | see business reason | prompt | api-52 |
| E00015.R53 | The reference integration's request has the schema `sdd-amber/agentcore-request` with the fields action, args, answers, model and project, and its response has the schema `sdd-amber/agentcore-response` with action, ok, result, status, progress, workspace and error. | see business reason | prompt | api-53 |
| E00015.R54 | Every response of the reference integration contains the project's status, so the caller always learns the next action. | see business reason | prompt | api-54 |
| E00015.R55 | The reference integration offers deterministic actions through the command line with `--json`, never through a shell string, and skill actions through the Agent SDK with the prompt `/sdd-amber:<skill> <args>` and `--answers`. | see business reason | prompt | api-55 |
| E00015.R56 | The reference integration does not offer `init` and `presets` as actions. | see business reason | prompt | api-56 |
| E00015.R57 | A long-running skill action of the reference integration returns at once with `accepted` and the run, and a second skill action while a run is busy is refused with an error document. | see business reason | prompt | api-57 |
| E00015.R58 | The reference integration pushes results only when explicitly switched on, to a branch named after the run and never to the default branch. | see business reason | prompt | api-58 |
| E00015.R59 | Texts from `answers` and `submit` are passed only as file contents or arguments, never interpolated into a shell or a prompt. | see business reason | prompt | api-59 |
| E00015.R60 | `progress.json` has the schema `sdd-amber/progress` and fixed phase IDs, and it is the same structure for `implement` and rebuild runs. | see business reason | prompt | api-60 |
| E00015.R61 | The estimate has the fields remainingSeconds, finishAt, method, basis and confidence. | see business reason | prompt | api-61 |
| E00015.R62 | The status commands of runs print the same information live as JSON, including the stalled flag, and can print the complete rule list. | see business reason | prompt | api-62 |
| E00015.R63 | The command `last-run` writes a skill's result file after validating it, takes the next action from the project status, refreshes the project status file and refuses invalid input with exit code 2 without writing. | see business reason | prompt | api-63 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| api-1 | All plugin functions are subcommands of one program named `sdd-amber`. |
| api-2 | Every subcommand prints human-readable output by default and offers `--json` for machine-readable output; hook subcommands speak the hook protocol instead. |
| api-3 | No subcommand uses the network or performs a git write operation. |
| api-4 | Files are written atomically, as UTF-8, keeping the line-ending style of an existing file. |
| api-5 | A subcommand that changes blueprint files prints the list of changed files. |
| api-6 | Every subcommand that changes the blueprint appends one line to the local change log with the time, command, skill, changed references and result. |
| api-7 | The change log is rotated at 5 MB and the old part receives a numeric suffix. |
| api-8 | A check ends with pass (exit code 0), fail (exit code 1, also for validation errors) or unverified (exit code 3). |
| api-9 | A check that could not be performed (no adapter configured, YAML not readable, command not trusted) is reported as unverified and never as passed. |
| api-10 | Exit code 2 means the command could not run at all: wrong arguments, no blueprint or no Python version. |
| api-11 | The inbox status command additionally uses the exit codes 10 and 11. |
| api-12 | With `--json`, a failing command still prints a document with the schema `sdd-amber/error`, schema version 1 and an error with code, message and reference. |
| api-13 | The `preflight` command reports whether a Python interpreter and a blueprint were found, the blueprint root, the format check (ok, needs-migrate, too-new), whether the reference block with the rulebook import is present, the command trust state, the number of open inbox items and answered and unanswered questions, whether a rebuild is in progress and its step, and the models configured. |
| api-14 | Without a blueprint every skill except `init` stops and points to `/sdd-amber:init`. |
| api-15 | When the rulebook import is missing a skill reads `.amber/README.md` itself first; when it is present the rulebook is not read again. |
| api-16 | Every skill ends by writing its result (skill, start, end, result, summary, changed references, questions asked, next action) to the skill's last-run file. |
| api-17 | A skill that asks questions accepts its answers as a JSON file through `--answers <path>`. |
| api-18 | The five project commands (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) are executed only when the SHA-256 hash of their canonical JSON equals the hash stored in `.amber/.state/trust.json`. |
| api-19 | The trust command prints the project commands and stores their hash; with `--check` it only reports. |
| api-20 | When the hashes differ, hooks skip the commands silently, skills stop and explain, and the session line says so. |
| api-21 | The test command runs with the project root as working directory, without a shell, with a time limit of 30 minutes. |
| api-22 | In precise mode the program runs the test command and reads the JUnit report; a test belongs to a rule when the tag pattern matches its name, also tried against class name plus name. |
| api-23 | A test counts as passed only when it has no failure, error or skipped element, and a rule passes when at least one test is tagged with it and all its tagged tests passed. |
| api-24 | When the report is missing or older than the start of the run, every test counts as not passed. |
| api-25 | In coarse mode, the program scans the test files for rule tags and runs the test command; when it exits with 0, every rule with at least one tag passes, otherwise no rule passes. |
| api-26 | The tag scan is also used to find rules without tests and tests with unknown rule IDs. |
| api-27 | The promote command runs the tests and sets every given planned rule that passes to implemented with `Since: unreleased`. |
| api-28 | A rule that does not pass stays planned and is listed with the reason (no tagged test or a failing test). |
| api-29 | A rule verified by review is promoted only when the option `--reviewed` is given. |
| api-30 | The promote command accepts rule IDs, a whole area or all planned rules. |
| api-31 | The fingerprint command stores hashes of test files and protected files per area and verifies them, reporting changed, deleted and, for locked globs, added files. |
| api-32 | The progress command ticks a rule's checkbox only when all tests tagged with the rule pass, and its verify option fails when any test item is unticked. |
| api-33 | The API comparison compares paths, methods, parameters (name, location, required), request body, response status codes and the schemas' property names, types and required lists after resolving local references. |
| api-34 | In the API comparison, missing or changed elements are failures, and additional paths, methods or optional properties are warnings. |
| api-35 | The API comparison is unverified when no export command is configured, when no contract exists although `api` has rules mentioning REST, or when a YAML file cannot be read. |
| api-36 | The golden command runs every golden case through the configured adapter and compares the output with the expected file using the case's compare mode; a case whose adapter exits non-zero fails, and without an adapter all cases are unverified. |
| api-37 | The lock command creates an empty test lock to protect all tests and removes it again; removing is refused during a rebuild. |
| api-38 | Every JSON document the plugin writes or prints starts with `schema` (`sdd-amber/<name>`) and `schemaVersion`, and within a schema version fields are only added, never removed or renamed. |
| api-39 | Every JSON document and every JSON output has a JSON Schema shipped with the plugin, and the output validates against it. |
| api-40 | JSON uses camelCase keys, ISO 8601 timestamps with offset, paths relative to the blueprint root with forward slashes, `null` for unknown, UTF-8, two-space indentation and a fixed key order. |
| api-41 | Committed documents such as the audit index contain no timestamps, so they change only when their content changes. |
| api-42 | The project status file holds the plugin version, the blueprint's root, format version, project version and validity, the next action, the inbox state, the rule counts, the feature counts, the runs and the last runs, only as counts, states and references to detail files. |
| api-43 | The next action of the project status is one of none, answer-questions, run-resolve, run-implement, resume-run, fix-blocked, run-migrate, update-plugin, trust-commands or fix-validation. |
| api-44 | Every entry is referenced by one string format: `area:`, `layer:`, `rule:`, `rationale:`, `decision:`, `event:`, `req:`, `question:`, `comparison:`, `finding:`, `golden:` and `file:` followed by the ID, and a reference object carries `ref` and, where known, `path`, `line` and `anchor`. |
| api-45 | The command `get <ref>` resolves any reference and prints its reference, path, line, anchor, kind and parsed data, and exits with 1 for an unknown reference. |
| api-46 | The export command prints the whole blueprint as one JSON document with all entries and all reference links in both directions. |
| api-47 | Rules, decisions and events are never written from outside directly. |
| api-48 | The run state files have the fixed keys schema, schemaVersion, kind, state (running, paused, blocked, done, aborted), reason, step, area, attempt, startedAt, updatedAt, scope, progress, blocked and assumptions. |
| api-49 | The progress document has the sections run, current, percent, counts, phases, steps, rules and estimate, with the states pending, running, done, failed, blocked and skipped for phases, areas and steps, and planned, red, done and blocked for rules. |
| api-50 | A hook reads the JSON on standard input with at least `session_id`, `cwd` and `hook_event_name`, plus `tool_name` and `tool_input` for tool events, `stop_hook_active` and `last_assistant_message` for the stop event, and `agent_id` and `agent_type` inside subagents. |
| api-51 | A hook ends with exit code 0 and at most one JSON object on standard output, except the session-start hook, whose standard output is plain text. |
| api-52 | A file path in a hook input is absolute and may use backslashes on Windows. |
| api-53 | The reference integration's request has the schema `sdd-amber/agentcore-request` with the fields action, args, answers, model and project, and its response has the schema `sdd-amber/agentcore-response` with action, ok, result, status, progress, workspace and error. |
| api-54 | Every response of the reference integration contains the project's status, so the caller always learns the next action. |
| api-55 | The reference integration offers deterministic actions through the command line with `--json`, never through a shell string, and skill actions through the Agent SDK with the prompt `/sdd-amber:<skill> <args>` and `--answers`. |
| api-56 | The reference integration does not offer `init` and `presets` as actions. |
| api-57 | A long-running skill action of the reference integration returns at once with `accepted` and the run, and a second skill action while a run is busy is refused with an error document. |
| api-58 | The reference integration pushes results only when explicitly switched on, to a branch named after the run and never to the default branch. |
| api-59 | Texts from `answers` and `submit` are passed only as file contents or arguments, never interpolated into a shell or a prompt. |
| api-60 | `progress.json` has the schema `sdd-amber/progress` and fixed phase IDs, and it is the same structure for `implement` and rebuild runs. |
| api-61 | The estimate has the fields remainingSeconds, finishAt, method, basis and confidence. |
| api-62 | The status commands of runs print the same information live as JSON, including the stalled flag, and can print the complete rule list. |
| api-63 | The command `last-run` writes a skill's result file after validating it, takes the next action from the project status, refreshes the project status file and refuses invalid input with exit code 2 without writing. |

## Assumptions
None.
