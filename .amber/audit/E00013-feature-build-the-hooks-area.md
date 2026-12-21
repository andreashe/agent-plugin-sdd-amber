# E00013 – Build the hooks area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: hooks
- Rules: hooks-1, hooks-2, hooks-3, hooks-4, hooks-5, hooks-6, hooks-7, hooks-8, hooks-9, hooks-10, hooks-11, hooks-12, hooks-13, hooks-14, hooks-15, hooks-16, hooks-17, hooks-18, hooks-19, hooks-20, hooks-21, hooks-22, hooks-23, hooks-24, hooks-25, hooks-26, hooks-27, hooks-28, hooks-29, hooks-30, hooks-31, hooks-32, hooks-33, hooks-34, hooks-35, hooks-36, hooks-37, hooks-38, hooks-39, hooks-40, hooks-41, hooks-42, hooks-43, hooks-44, hooks-45, hooks-47, hooks-48, hooks-49, hooks-50, hooks-51, hooks-52, hooks-53, hooks-54, hooks-55, hooks-56, hooks-57, hooks-58, hooks-59, hooks-60, hooks-61, hooks-62, hooks-63, hooks-64
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the hooks area of the plugin: the plugin registers exactly four hooks (SessionStart, PreToolUse, PostToolUse, Stop) and ships a launcher that starts them.

## Business reason
Plugins may be installed for all projects, so a hook must never disturb a project or session it has no business in. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00013.R1 | Every hook does nothing, silently and with exit code 0, when no blueprint exists. | see business reason | prompt | hooks-1 |
| E00013.R2 | A hook does nothing when Python is missing, the blueprint's format version is higher than supported, `amber.json` is malformed, or an internal error occurs; an internal error may exit with code 1 and a message on stderr. | see business reason | prompt | hooks-2 |
| E00013.R3 | No hook ever exits with code 2; hooks block only through their JSON output. | see business reason | prompt | hooks-3 |
| E00013.R4 | A hook never calls a model, never uses the network, never performs a git write operation and never writes outside `.amber/.state/`, except that the lint step runs the project's formatter on the edited file. | see business reason | prompt | hooks-4 |
| E00013.R5 | Each hook's behavior can be switched off in `amber.json` under `hooks` (`sessionStart`, `stopCheck`, `testGuard`), and a missing key means on. | see business reason | prompt | hooks-5 |
| E00013.R6 | The blueprint is found starting from the `cwd` field of the hook input, falling back to the project directory variable. | see business reason | prompt | hooks-6 |
| E00013.R7 | Hooks normalize all paths from backslashes to forward slashes before comparing, and compare case-insensitively on Windows. | see business reason | prompt | hooks-7 |
| E00013.R8 | Any text a hook adds to the context or as feedback is cut to 9,000 characters with a suffix that tells the reader to run `sdd-amber status`. | see business reason | prompt | hooks-8 |
| E00013.R9 | Typical durations on a normal laptop are: under 50 ms without a blueprint, under 300 ms for the guard and the edit log without linting, and under 1 s for the stop check and the session line. | see business reason | prompt | hooks-9 |
| E00013.R10 | The launcher finds a Python interpreter by trying `python3`, `python` and, on Windows, `py -3`, in this order, and accepts the first that reports version 3.9 or newer. | see business reason | prompt | hooks-10 |
| E00013.R11 | The launcher starts the program with the plugin's script folder on the module path, without writing bytecode into the plugin directory, and with UTF-8 input and output. | see business reason | prompt | hooks-11 |
| E00013.R12 | Without a suitable interpreter, a normal subcommand prints one line to stderr ('sdd-amber needs Python 3.9 or newer on PATH') and exits with code 2. | see business reason | prompt | hooks-12 |
| E00013.R13 | Without a suitable interpreter, a hook subcommand exits with code 0 and no output, except the session-start hook, which prints the same line to stdout once. | see business reason | prompt | hooks-13 |
| E00013.R14 | Before starting Python, a hook exits with code 0 immediately when no blueprint is found walking up from the project directory or the current directory. | see business reason | prompt | hooks-14 |
| E00013.R15 | The guard exits immediately without starting Python when the tool is `Read`, `Grep`, `Glob` or `Bash` and no rebuild state, implement state, test lock exists and the hook input does not contain the text `amber-`. | see business reason | prompt | hooks-15 |
| E00013.R16 | A launcher for `cmd.exe` and PowerShell exists next to the shell launcher and behaves the same way. | see business reason | prompt | hooks-16 |
| E00013.R17 | The shell launcher starts with a shebang line. | see business reason | prompt | hooks-17 |
| E00013.R18 | The session-start hook prints at most one line of plain text, and nothing when there is nothing to report. | see business reason | prompt | hooks-18 |
| E00013.R19 | The session line contains only the parts that apply: open inbox items with unanswered questions, planned rules, an outdated blueprint format, untrusted project commands, and a rebuild or implement run in progress or paused with its progress. | see business reason | prompt | hooks-19 |
| E00013.R20 | The session-start hook deletes edit logs older than 7 days and regenerates the inbox status file and the project status file. | see business reason | prompt | hooks-20 |
| E00013.R21 | After `Write`, `Edit`, `MultiEdit` and `NotebookEdit`, the hook appends the edited file's project-relative path to the session's edit log; files outside the project root are ignored. | see business reason | prompt | hooks-21 |
| E00013.R22 | When the edited file lies under `.amber/inbox/`, the inbox status file is regenerated. | see business reason | prompt | hooks-22 |
| E00013.R23 | Linting runs only when lint on edit is on, the commands are trusted, and the file lies inside the project root, outside `.amber/`, and matches a lint rule; the first matching rule is used. | see business reason | prompt | hooks-23 |
| E00013.R24 | Linting runs the rule's format command and then its lint command, each limited to 60 seconds and without a shell. | see business reason | prompt | hooks-24 |
| E00013.R25 | When the linter exits non-zero, the hook blocks with the linter output cut to 4,000 characters, keeping the beginning. | see business reason | prompt | hooks-25 |
| E00013.R26 | When the formatter changed the file, the feedback says the file was reformatted and must be read again. | see business reason | prompt | hooks-26 |
| E00013.R27 | From the fourth consecutive lint failure on the same file the hook stops blocking and adds a note to stop retrying and record the problem in the inbox; a successful lint resets the counter. | see business reason | prompt | hooks-27 |
| E00013.R28 | A missing lint tool is reported once per session as a note, not as a lint failure. | see business reason | prompt | hooks-28 |
| E00013.R29 | The stop check allows the stop when no blueprint exists, the stop check is switched off, or the format version is too new. | see business reason | prompt | hooks-29 |
| E00013.R30 | While a run is running and has made progress since the previous block (or there was no previous block in this turn), the stop check blocks with a message to continue the loop with the run's next command, also when the stop hook is already active. | see business reason | prompt | hooks-30 |
| E00013.R31 | While a run is running and has made no progress since the previous block, the stop check allows the stop and pauses the run with the reason 'stopped without progress'. | see business reason | prompt | hooks-31 |
| E00013.R32 | The blueprint check below is skipped while a run is running. | see business reason | prompt | hooks-32 |
| E00013.R33 | Outside a run, the stop check allows the stop when the stop hook is already active, which limits reminders to one per user turn. | see business reason | prompt | hooks-33 |
| E00013.R34 | The stop check allows the stop when the session's edit log is empty. | see business reason | prompt | hooks-34 |
| E00013.R35 | When the last assistant message contains `Blueprint unchanged:`, the stop check clears the edit log and allows the stop. | see business reason | prompt | hooks-35 |
| E00013.R36 | Logged files are mapped to areas through the configured area paths or, without an entry, through a path segment equal to the area ID; test files, files under `docs/` and files that belong to no area are ignored. | see business reason | prompt | hooks-36 |
| E00013.R37 | An area counts as covered when the log contains a path under its behavior folder or any path under the inbox. | see business reason | prompt | hooks-37 |
| E00013.R38 | The stop check collects planned rules of areas whose source files or spec were edited, and the non-removed rules of those areas that no audit event mentions. | see business reason | prompt | hooks-38 |
| E00013.R39 | The edit log is cleared after each evaluation, so the same edits never cause a second reminder. | see business reason | prompt | hooks-39 |
| E00013.R40 | The stop check blocks only when an edited area is not covered or planned or origin-less rules were collected, and its feedback names the areas and rule IDs and tells Claude how to proceed (update the spec, say 'Blueprint unchanged: <reason>', promote the rules, or record the request). | see business reason | prompt | hooks-40 |
| E00013.R41 | The stop check neither runs tests nor reads git. | see business reason | prompt | hooks-41 |
| E00013.R42 | Edits made through shell commands are not in the edit log; the documentation states this limitation. | see business reason | prompt | hooks-42 |
| E00013.R43 | The guard is registered for `Write`, `Edit`, `MultiEdit`, `NotebookEdit`, `Read`, `Grep`, `Glob` and `Bash`, denies with a reason that says what is protected and what to do instead, and prints nothing when it has no objection. | see business reason | prompt | hooks-43 |
| E00013.R44 | The guard never allows anything; it never bypasses the user's permission settings. | see business reason | prompt | hooks-44 |
| E00013.R45 | Policies are checked in the order script-owned files, test protection, plugin agents, run in progress, and the first that denies wins. | see business reason | prompt | hooks-45 |
| E00013.R46 | When `.amber/.lock-tests` exists and the test guard is on, writes to locked files are denied; each line of the file is a path or glob, and an empty file locks everything under the test paths. | see business reason | prompt | hooks-47 |
| E00013.R47 | The user can lock all tests manually and unlock them again, and unlocking is refused while a rebuild is in progress. | see business reason | prompt | hooks-48 |
| E00013.R48 | An agent is recognized when the part of `agent_type` after the last `:` starts with `amber-`, and both the namespaced and the bare form work; agent-specific rules apply only when a subagent identifier is present. | see business reason | prompt | hooks-49 |
| E00013.R49 | The extractor and the reviewer may write only under `.amber/inbox/`. | see business reason | prompt | hooks-50 |
| E00013.R50 | The judge may write only `.amber/layers/tech/comparisons/A*/scores-*.json`. | see business reason | prompt | hooks-51 |
| E00013.R51 | The verifier may write only under `.amber/inbox/` and `.amber/rebuild-verdicts.json`. | see business reason | prompt | hooks-52 |
| E00013.R52 | The resolver and the architect may write anywhere under `.amber/` except script-owned files, and nothing outside it. | see business reason | prompt | hooks-53 |
| E00013.R53 | The test writer may write only under the test paths and `.amber/inbox/`, and never to locked files. | see business reason | prompt | hooks-54 |
| E00013.R54 | The implementer may write the project and `.amber/inbox/`, but not the test paths, locked files, protected paths or the rest of `.amber/`. | see business reason | prompt | hooks-55 |
| E00013.R55 | Git write operations in shell commands are denied for all plugin agents. | see business reason | prompt | hooks-56 |
| E00013.R56 | While a rebuild or implement run is running, writes by the main conversation and by any agent that is not a plugin agent are denied everywhere except `.amber/inbox/`, with the reason that only the agent named by the next-step command writes during a run. | see business reason | prompt | hooks-57 |
| E00013.R57 | From the end of the skeleton step on, writes to `.amber/amber.json` and the protected paths are denied for everyone. | see business reason | prompt | hooks-58 |
| E00013.R58 | During a rebuild, reading the source path is denied for everyone except the architect when old code is reference-only, and for everyone when it is none; writes under the source path are always denied; git write operations are denied for everyone. | see business reason | prompt | hooks-59 |
| E00013.R59 | A shell command is denied when it contains a git write operation where those are denied, when it names a protected path and contains a writing construct (`>`, `>>`, `tee`, `sed -i`, `rm`, `mv`, `cp`, `truncate`, `install`), or when it names the source path while reading it is denied. | see business reason | prompt | hooks-60 |
| E00013.R60 | The documentation states plainly that shell commands can be analysed only approximately and that fingerprint and hash checks catch what the guard cannot see. | see business reason | prompt | hooks-61 |
| E00013.R61 | Writes are always denied to `.amber/.guard-canary`, `.amber/.state/**` (except the two exceptions below), `.amber/rebuild-state.json`, `.amber/rebuild-progress.md`, `.amber/.lock-tests`, `.amber/inbox/status.json`, `.amber/status.json`, `.amber/progress.json`, `.amber/audit/**` and every `decisions/index.md`, with a reason naming the command to use instead. | see business reason | prompt | hooks-62 |
| E00013.R62 | The prompt source of `audit new` (`.amber/.state/audit-draft-source.md`) may be written by the main conversation and by the resolver, but never by other agents and never while a run is running. | see business reason | prompt | hooks-63 |
| E00013.R63 | The resolver's work files under `.amber/.state/work/` may be written by the main conversation and by the resolver, and by no other agent. | see business reason | prompt | hooks-64 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| hooks-1 | Every hook does nothing, silently and with exit code 0, when no blueprint exists. |
| hooks-2 | A hook does nothing when Python is missing, the blueprint's format version is higher than supported, `amber.json` is malformed, or an internal error occurs; an internal error may exit with code 1 and a message on stderr. |
| hooks-3 | No hook ever exits with code 2; hooks block only through their JSON output. |
| hooks-4 | A hook never calls a model, never uses the network, never performs a git write operation and never writes outside `.amber/.state/`, except that the lint step runs the project's formatter on the edited file. |
| hooks-5 | Each hook's behavior can be switched off in `amber.json` under `hooks` (`sessionStart`, `stopCheck`, `testGuard`), and a missing key means on. |
| hooks-6 | The blueprint is found starting from the `cwd` field of the hook input, falling back to the project directory variable. |
| hooks-7 | Hooks normalize all paths from backslashes to forward slashes before comparing, and compare case-insensitively on Windows. |
| hooks-8 | Any text a hook adds to the context or as feedback is cut to 9,000 characters with a suffix that tells the reader to run `sdd-amber status`. |
| hooks-9 | Typical durations on a normal laptop are: under 50 ms without a blueprint, under 300 ms for the guard and the edit log without linting, and under 1 s for the stop check and the session line. |
| hooks-10 | The launcher finds a Python interpreter by trying `python3`, `python` and, on Windows, `py -3`, in this order, and accepts the first that reports version 3.9 or newer. |
| hooks-11 | The launcher starts the program with the plugin's script folder on the module path, without writing bytecode into the plugin directory, and with UTF-8 input and output. |
| hooks-12 | Without a suitable interpreter, a normal subcommand prints one line to stderr ('sdd-amber needs Python 3.9 or newer on PATH') and exits with code 2. |
| hooks-13 | Without a suitable interpreter, a hook subcommand exits with code 0 and no output, except the session-start hook, which prints the same line to stdout once. |
| hooks-14 | Before starting Python, a hook exits with code 0 immediately when no blueprint is found walking up from the project directory or the current directory. |
| hooks-15 | The guard exits immediately without starting Python when the tool is `Read`, `Grep`, `Glob` or `Bash` and no rebuild state, implement state, test lock exists and the hook input does not contain the text `amber-`. |
| hooks-16 | A launcher for `cmd.exe` and PowerShell exists next to the shell launcher and behaves the same way. |
| hooks-17 | The shell launcher starts with a shebang line. |
| hooks-18 | The session-start hook prints at most one line of plain text, and nothing when there is nothing to report. |
| hooks-19 | The session line contains only the parts that apply: open inbox items with unanswered questions, planned rules, an outdated blueprint format, untrusted project commands, and a rebuild or implement run in progress or paused with its progress. |
| hooks-20 | The session-start hook deletes edit logs older than 7 days and regenerates the inbox status file and the project status file. |
| hooks-21 | After `Write`, `Edit`, `MultiEdit` and `NotebookEdit`, the hook appends the edited file's project-relative path to the session's edit log; files outside the project root are ignored. |
| hooks-22 | When the edited file lies under `.amber/inbox/`, the inbox status file is regenerated. |
| hooks-23 | Linting runs only when lint on edit is on, the commands are trusted, and the file lies inside the project root, outside `.amber/`, and matches a lint rule; the first matching rule is used. |
| hooks-24 | Linting runs the rule's format command and then its lint command, each limited to 60 seconds and without a shell. |
| hooks-25 | When the linter exits non-zero, the hook blocks with the linter output cut to 4,000 characters, keeping the beginning. |
| hooks-26 | When the formatter changed the file, the feedback says the file was reformatted and must be read again. |
| hooks-27 | From the fourth consecutive lint failure on the same file the hook stops blocking and adds a note to stop retrying and record the problem in the inbox; a successful lint resets the counter. |
| hooks-28 | A missing lint tool is reported once per session as a note, not as a lint failure. |
| hooks-29 | The stop check allows the stop when no blueprint exists, the stop check is switched off, or the format version is too new. |
| hooks-30 | While a run is running and has made progress since the previous block (or there was no previous block in this turn), the stop check blocks with a message to continue the loop with the run's next command, also when the stop hook is already active. |
| hooks-31 | While a run is running and has made no progress since the previous block, the stop check allows the stop and pauses the run with the reason 'stopped without progress'. |
| hooks-32 | The blueprint check below is skipped while a run is running. |
| hooks-33 | Outside a run, the stop check allows the stop when the stop hook is already active, which limits reminders to one per user turn. |
| hooks-34 | The stop check allows the stop when the session's edit log is empty. |
| hooks-35 | When the last assistant message contains `Blueprint unchanged:`, the stop check clears the edit log and allows the stop. |
| hooks-36 | Logged files are mapped to areas through the configured area paths or, without an entry, through a path segment equal to the area ID; test files, files under `docs/` and files that belong to no area are ignored. |
| hooks-37 | An area counts as covered when the log contains a path under its behavior folder or any path under the inbox. |
| hooks-38 | The stop check collects planned rules of areas whose source files or spec were edited, and the non-removed rules of those areas that no audit event mentions. |
| hooks-39 | The edit log is cleared after each evaluation, so the same edits never cause a second reminder. |
| hooks-40 | The stop check blocks only when an edited area is not covered or planned or origin-less rules were collected, and its feedback names the areas and rule IDs and tells Claude how to proceed (update the spec, say 'Blueprint unchanged: <reason>', promote the rules, or record the request). |
| hooks-41 | The stop check neither runs tests nor reads git. |
| hooks-42 | Edits made through shell commands are not in the edit log; the documentation states this limitation. |
| hooks-43 | The guard is registered for `Write`, `Edit`, `MultiEdit`, `NotebookEdit`, `Read`, `Grep`, `Glob` and `Bash`, denies with a reason that says what is protected and what to do instead, and prints nothing when it has no objection. |
| hooks-44 | The guard never allows anything; it never bypasses the user's permission settings. |
| hooks-45 | Policies are checked in the order script-owned files, test protection, plugin agents, run in progress, and the first that denies wins. |
| hooks-47 | When `.amber/.lock-tests` exists and the test guard is on, writes to locked files are denied; each line of the file is a path or glob, and an empty file locks everything under the test paths. |
| hooks-48 | The user can lock all tests manually and unlock them again, and unlocking is refused while a rebuild is in progress. |
| hooks-49 | An agent is recognized when the part of `agent_type` after the last `:` starts with `amber-`, and both the namespaced and the bare form work; agent-specific rules apply only when a subagent identifier is present. |
| hooks-50 | The extractor and the reviewer may write only under `.amber/inbox/`. |
| hooks-51 | The judge may write only `.amber/layers/tech/comparisons/A*/scores-*.json`. |
| hooks-52 | The verifier may write only under `.amber/inbox/` and `.amber/rebuild-verdicts.json`. |
| hooks-53 | The resolver and the architect may write anywhere under `.amber/` except script-owned files, and nothing outside it. |
| hooks-54 | The test writer may write only under the test paths and `.amber/inbox/`, and never to locked files. |
| hooks-55 | The implementer may write the project and `.amber/inbox/`, but not the test paths, locked files, protected paths or the rest of `.amber/`. |
| hooks-56 | Git write operations in shell commands are denied for all plugin agents. |
| hooks-57 | While a rebuild or implement run is running, writes by the main conversation and by any agent that is not a plugin agent are denied everywhere except `.amber/inbox/`, with the reason that only the agent named by the next-step command writes during a run. |
| hooks-58 | From the end of the skeleton step on, writes to `.amber/amber.json` and the protected paths are denied for everyone. |
| hooks-59 | During a rebuild, reading the source path is denied for everyone except the architect when old code is reference-only, and for everyone when it is none; writes under the source path are always denied; git write operations are denied for everyone. |
| hooks-60 | A shell command is denied when it contains a git write operation where those are denied, when it names a protected path and contains a writing construct (`>`, `>>`, `tee`, `sed -i`, `rm`, `mv`, `cp`, `truncate`, `install`), or when it names the source path while reading it is denied. |
| hooks-61 | The documentation states plainly that shell commands can be analysed only approximately and that fingerprint and hash checks catch what the guard cannot see. |
| hooks-62 | Writes are always denied to `.amber/.guard-canary`, `.amber/.state/**` (except the two exceptions below), `.amber/rebuild-state.json`, `.amber/rebuild-progress.md`, `.amber/.lock-tests`, `.amber/inbox/status.json`, `.amber/status.json`, `.amber/progress.json`, `.amber/audit/**` and every `decisions/index.md`, with a reason naming the command to use instead. |
| hooks-63 | The prompt source of `audit new` (`.amber/.state/audit-draft-source.md`) may be written by the main conversation and by the resolver, but never by other agents and never while a run is running. |
| hooks-64 | The resolver's work files under `.amber/.state/work/` may be written by the main conversation and by the resolver, and by no other agent. |

## Assumptions
None.
