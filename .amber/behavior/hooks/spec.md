# Hooks

<!-- amber:area id=hooks -->

## Purpose
The plugin registers exactly four hooks (SessionStart, PreToolUse, PostToolUse, Stop) and ships a launcher that starts them. They keep the blueprint in step with the code, enforce every write and read restriction, and stay invisible where there is nothing to do. This area also covers the launcher in `bin/`.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| hooks-1 | Every hook does nothing, silently and with exit code 0, when no blueprint exists. | implemented | 0.1.0 | test | D00018 |
| hooks-2 | A hook does nothing when Python is missing, the blueprint's format version is higher than supported, `amber.json` is malformed, or an internal error occurs; an internal error may exit with code 1 and a message on stderr. | implemented | 0.1.0 | test | D00018 |
| hooks-3 | No hook ever exits with code 2; hooks block only through their JSON output. | implemented | 0.1.0 | test | D00018 |
| hooks-4 | ~~A hook never calls a model, never uses the network, never performs a git write operation and never writes outside `.amber/.state/`, except that the lint step runs the project's formatter on the edited file.~~ | removed | — | test | D00136 |
| hooks-5 | Each hook's behavior can be switched off in `amber.json` under `hooks` (`sessionStart`, `stopCheck`, `testGuard`), and a missing key means on. | implemented | 0.1.0 | test | — |
| hooks-6 | The blueprint is found starting from the `cwd` field of the hook input, falling back to the project directory variable. | implemented | 0.1.0 | test | — |
| hooks-7 | Hooks normalize all paths from backslashes to forward slashes before comparing, and compare case-insensitively on Windows. | implemented | 0.1.0 | test | — |
| hooks-8 | Any text a hook adds to the context or as feedback is cut to 9,000 characters with a suffix that tells the reader to run `sdd-amber status`. | implemented | 0.1.0 | test | D00047 |
| hooks-9 | ~~Typical durations on a normal laptop are: under 50 ms without a blueprint, under 300 ms for the guard and the edit log without linting, and under 1 s for the stop check and the session line.~~ | removed | — | review | D00018, D00144 |
| hooks-10 | The launcher finds a Python interpreter by trying `python3`, `python` and, on Windows, `py -3`, in this order, and accepts the first that reports version 3.9 or newer. | implemented | 0.1.0 | test | — |
| hooks-11 | The launcher starts the program with the plugin's script folder on the module path, without writing bytecode into the plugin directory, and with UTF-8 input and output. | implemented | 0.1.0 | test | — |
| hooks-12 | Without a suitable interpreter, a normal subcommand prints one line to stderr ('sdd-amber needs Python 3.9 or newer on PATH') and exits with code 2. | implemented | 0.1.0 | test | — |
| hooks-13 | Without a suitable interpreter, a hook subcommand exits with code 0 and no output, except the session-start hook, which prints the same line to stdout once. | implemented | 0.1.0 | test | — |
| hooks-14 | Before starting Python, a hook exits with code 0 immediately when no blueprint is found walking up from the project directory or the current directory. | implemented | 0.1.0 | test | — |
| hooks-15 | The guard exits immediately without starting Python when the tool is `Read`, `Grep`, `Glob` or `Bash` and no rebuild state, implement state, test lock exists and the hook input does not contain the text `amber-`. | implemented | 0.1.0 | test | — |
| hooks-16 | A launcher for `cmd.exe` and PowerShell exists next to the shell launcher and behaves the same way. | implemented | 0.1.0 | test | — |
| hooks-17 | The shell launcher starts with a shebang line. | implemented | 0.1.0 | test | D00044 |
| hooks-18 | The session-start hook prints at most one line of plain text, and nothing when there is nothing to report. | implemented | 0.1.0 | test | — |
| hooks-19 | ~~The session line contains only the parts that apply: open inbox items with unanswered questions, planned rules, an outdated blueprint format, untrusted project commands, and a rebuild or implement run in progress or paused with its progress.~~ | removed | 0.1.0 | test | D00123 |
| hooks-20 | The session-start hook deletes edit logs older than 7 days and regenerates the inbox status file and the project status file. | implemented | 0.1.0 | test | — |
| hooks-21 | After `Write`, `Edit`, `MultiEdit` and `NotebookEdit`, the hook appends the edited file's project-relative path to the session's edit log; files outside the project root are ignored. | implemented | 0.1.0 | test | D00019 |
| hooks-22 | When the edited file lies under `.amber/inbox/`, the inbox status file is regenerated. | implemented | 0.1.0 | test | — |
| hooks-23 | ~~Linting runs only when lint on edit is on, the commands are trusted, and the file lies inside the project root, outside `.amber/`, and matches a lint rule; the first matching rule is used.~~ | removed | 0.1.0 | test | D00138 |
| hooks-24 | Linting runs the rule's format command and then its lint command, each limited to 60 seconds and without a shell. | implemented | 0.1.0 | test | — |
| hooks-25 | When the linter exits non-zero, the hook blocks with the linter output cut to 4,000 characters, keeping the beginning. | implemented | 0.1.0 | test | — |
| hooks-26 | When the formatter changed the file, the feedback says the file was reformatted and must be read again. | implemented | 0.1.0 | test | — |
| hooks-27 | From the fourth consecutive lint failure on the same file the hook stops blocking and adds a note to stop retrying and record the problem in the inbox; a successful lint resets the counter. | implemented | 0.1.0 | test | — |
| hooks-28 | A missing lint tool is reported once per session as a note, not as a lint failure. | implemented | 0.1.0 | test | — |
| hooks-29 | The stop check allows the stop when no blueprint exists, the stop check is switched off, or the format version is too new. | implemented | 0.1.0 | test | D00019 |
| hooks-30 | While a run is running and has made progress since the previous block (or there was no previous block in this turn), the stop check blocks with a message to continue the loop with the run's next command, also when the stop hook is already active. | implemented | 0.1.0 | test | D00048 |
| hooks-31 | ~~While a run is running and has made no progress since the previous block, the stop check allows the stop and pauses the run with the reason 'stopped without progress'.~~ | removed | 0.1.0 | test | D00120 |
| hooks-32 | The blueprint check below is skipped while a run is running. | implemented | 0.1.0 | test | — |
| hooks-33 | Outside a run, the stop check allows the stop when the stop hook is already active, which limits reminders to one per user turn. | implemented | 0.1.0 | test | D00048 |
| hooks-34 | The stop check allows the stop when the session's edit log is empty. | implemented | 0.1.0 | test | — |
| hooks-35 | When the last assistant message contains `Blueprint unchanged:`, the stop check clears the edit log and allows the stop. | implemented | 0.1.0 | test | — |
| hooks-36 | Logged files are mapped to areas through the configured area paths or, without an entry, through a path segment equal to the area ID; test files, files under `docs/` and files that belong to no area are ignored. | implemented | 0.1.0 | test | D00031 |
| hooks-37 | An area counts as covered when the log contains a path under its behavior folder or any path under the inbox. | implemented | 0.1.0 | test | — |
| hooks-38 | ~~The stop check collects planned rules of areas whose source files or spec were edited, and the non-removed rules of those areas that no audit event mentions.~~ | removed | 0.1.0 | test | D00112 |
| hooks-66 | The stop check collects planned rules of areas whose source files were edited (not of areas whose spec alone was edited), and the non-removed rules of areas whose source files or spec were edited that no audit event mentions. | implemented | 0.1.0 | test | D00112 |
| hooks-67 | Only the reviewer may write the review findings files under `.amber/.state/review/`. | implemented | 0.1.0 | test | D00116 |
| hooks-68 | While a run is running and has made no progress since the previous block, the stop check allows the stop; it pauses the run with the reason 'stopped without progress' unless the current step was handed out and the run is not stalled, in which case the run keeps running. | implemented | 0.1.0 | test | D00120 |
| hooks-69 | ~~The session line contains only the parts that apply: an automatic migration that was just done with its backup path, open inbox items with unanswered questions, planned rules, a blueprint format that could not be migrated, untrusted project commands, and a rebuild or implement run in progress or paused with its progress.~~ | removed | 0.1.0 | test | D00138 |
| hooks-39 | The edit log is cleared after each evaluation, so the same edits never cause a second reminder. | implemented | 0.1.0 | test | — |
| hooks-40 | The stop check blocks only when an edited area is not covered or planned or origin-less rules were collected, and its feedback names the areas and rule IDs and tells Claude how to proceed (update the spec, say 'Blueprint unchanged: <reason>', promote the rules, or record the request). | implemented | 0.1.0 | test | — |
| hooks-41 | The stop check neither runs tests nor reads git. | implemented | 0.1.0 | test | — |
| hooks-42 | Edits made through shell commands are not in the edit log; the documentation states this limitation. | implemented | 0.1.0 | review | D00019 |
| hooks-43 | The guard is registered for `Write`, `Edit`, `MultiEdit`, `NotebookEdit`, `Read`, `Grep`, `Glob` and `Bash`, denies with a reason that says what is protected and what to do instead, and prints nothing when it has no objection. | implemented | 0.1.0 | test | D00020 |
| hooks-44 | The guard never allows anything; it never bypasses the user's permission settings. | implemented | 0.1.0 | test | — |
| hooks-45 | Policies are checked in the order script-owned files, test protection, plugin agents, run in progress, and the first that denies wins. | implemented | unreleased | test | — |
| hooks-46 | ~~Writes are always denied to `.amber/.guard-canary`, `.amber/.state/**`, `.amber/rebuild-state.json`, `.amber/rebuild-progress.md`, `.amber/.lock-tests`, `.amber/inbox/status.json`, `.amber/status.json`, `.amber/progress.json`, `.amber/audit/**` and every `decisions/index.md`, with a reason naming the command to use instead.~~ | removed | — | test | D00100 |
| hooks-47 | When `.amber/.lock-tests` exists and the test guard is on, writes to locked files are denied; each line of the file is a path or glob, and an empty file locks everything under the test paths. | implemented | 0.1.0 | test | — |
| hooks-48 | The user can lock all tests manually and unlock them again, and unlocking is refused while a rebuild is in progress. | implemented | 0.1.0 | test | — |
| hooks-49 | An agent is recognized when the part of `agent_type` after the last `:` starts with `amber-`, and both the namespaced and the bare form work; agent-specific rules apply only when a subagent identifier is present. | implemented | 0.1.0 | test | D00042 |
| hooks-50 | The extractor and the reviewer may write only under `.amber/inbox/`. | implemented | 0.1.0 | test | — |
| hooks-51 | The judge may write only `.amber/layers/tech/comparisons/A*/scores-*.json`. | implemented | 0.1.0 | test | — |
| hooks-52 | The verifier may write only under `.amber/inbox/` and `.amber/rebuild-verdicts.json`. | implemented | 0.1.0 | test | — |
| hooks-53 | The resolver and the architect may write anywhere under `.amber/` except script-owned files, and nothing outside it. | implemented | 0.1.0 | test | — |
| hooks-54 | The test writer may write only under the test paths and `.amber/inbox/`, and never to locked files. | implemented | 0.1.0 | test | — |
| hooks-55 | ~~The implementer may write the project and `.amber/inbox/`, but not the test paths, locked files, protected paths or the rest of `.amber/`.~~ | removed | 0.1.0 | test | D00127 |
| hooks-56 | Git write operations in shell commands are denied for all plugin agents. | implemented | 0.1.0 | test | — |
| hooks-57 | While a rebuild or implement run is running, writes by the main conversation and by any agent that is not a plugin agent are denied everywhere except `.amber/inbox/`, with the reason that only the agent named by the next-step command writes during a run. | implemented | 0.1.0 | test | — |
| hooks-58 | From the end of the skeleton step on, writes to `.amber/amber.json` and the protected paths are denied for everyone. | implemented | 0.1.0 | test | — |
| hooks-59 | During a rebuild, reading the source path is denied for everyone except the architect when old code is reference-only, and for everyone when it is none; writes under the source path are always denied; git write operations are denied for everyone. | implemented | 0.1.0 | test | — |
| hooks-60 | A shell command is denied when it contains a git write operation where those are denied, when it names a protected path and contains a writing construct (`>`, `>>`, `tee`, `sed -i`, `rm`, `mv`, `cp`, `truncate`, `install`), or when it names the source path while reading it is denied. | implemented | 0.1.0 | test | — |
| hooks-61 | The documentation states plainly that shell commands can be analysed only approximately and that fingerprint and hash checks catch what the guard cannot see. | implemented | 0.1.0 | review | D00020 |
| hooks-62 | Writes are always denied to `.amber/.guard-canary`, `.amber/.state/**` (except the two exceptions below), `.amber/rebuild-state.json`, `.amber/rebuild-progress.md`, `.amber/.lock-tests`, `.amber/inbox/status.json`, `.amber/status.json`, `.amber/progress.json`, `.amber/audit/**` and every `decisions/index.md`, with a reason naming the command to use instead. | implemented | 0.1.0 | test | D00100 |
| hooks-63 | The prompt source of `audit new` (`.amber/.state/audit-draft-source.md`) may be written by the main conversation and by the resolver, but never by other agents and never while a run is running. | implemented | 0.1.0 | test | D00100 |
| hooks-64 | The resolver's work files under `.amber/.state/work/` may be written by the main conversation and by the resolver, and by no other agent. | implemented | 0.1.0 | test | D00100 |
| hooks-65 | A path counts as outside the project only when it is outside both by its written form and after symbolic links and junctions are resolved. | implemented | 0.1.0 | test | D00105 |
| hooks-70 | The implementer may write the project and `.amber/inbox/`, but not the test paths, locked files or the rest of `.amber/`; it may write the protected paths only while a rebuild is running whose skeleton step is not finished. | implemented | 0.1.0 | test | D00127 |
| hooks-71 | A hook never calls a model, uses the network only to deliver notifications after its own work, never performs a git write operation and never writes outside `.amber/.state/`, except that the lint step runs the project's formatter on the edited file. | implemented | 0.2.0 | test | D00136 |
| hooks-72 | Linting runs only when lint on edit is on and the file lies inside the project root, outside `.amber/`, and matches a lint rule; the first matching rule is used. | implemented | 0.2.0 | test | D00138 |
| hooks-73 | The session line contains only the parts that apply: an automatic migration that was just done with its backup path, open inbox items with unanswered questions, planned rules, a blueprint format that could not be migrated, and a rebuild or implement run in progress or paused with its progress. | implemented | 0.2.0 | test | D00138 |
| hooks-74 | Typical durations on a normal laptop are: under 200 ms without a blueprint, under 700 ms for the guard and the edit log without linting, and under 1.5 s for the stop check and the session line. | implemented | unreleased | review | D00144 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| hooks-F1 | The plugin registers exactly four hooks: `SessionStart` (timeout 10), `PreToolUse` with the matcher `Write\|Edit\|MultiEdit\|NotebookEdit\|Read\|Grep\|Glob\|Bash` (timeout 10), `PostToolUse` with the matcher `Write\|Edit\|MultiEdit\|NotebookEdit` (timeout 150) and `Stop` (timeout 10); each runs `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber" hook <name>` with `session-start`, `pre-tool`, `post-edit` and `stop`, and the file starts with the description `sdd-amber: keeps the blueprint in step with the code and protects tests during a rebuild.` | implemented | 0.1.0 | test | build-instructions-v2.md section 6.7 |
| hooks-F2 | No hook is added to agent or skill frontmatter. | implemented | unreleased | test | build-instructions-v2.md section 6.7 |
| hooks-F3 | A change without blueprint impact is announced by the exact phrase `Blueprint unchanged: <reason>` at the end of Claude's answer. | implemented | 0.1.0 | test | build-instructions-v2.md section 6.2 |
| hooks-F4 | The guard denies in the format `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "…"}}` and the other hooks block in the format `{"decision": "block", "reason": "…"}`. | implemented | 0.1.0 | test | build-instructions-v2.md section 0.1 and 6.5 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| hooks-1, hooks-2, hooks-3, hooks-4, hooks-5, hooks-6, hooks-7, hooks-8, hooks-9 | Plugins may be installed for all projects, so a hook must never disturb a project or session it has no business in. | stated | D00018 |
| hooks-10, hooks-11, hooks-12, hooks-13, hooks-14, hooks-15, hooks-16, hooks-17 | The launcher must work on every supported platform and cost nothing where the plugin has nothing to do. | stated | D00014 |
| hooks-18, hooks-19, hooks-20 | The session line costs tokens in every session and must say only what matters. | stated | D00018 |
| hooks-21, hooks-22, hooks-23, hooks-24, hooks-25, hooks-26, hooks-27, hooks-28 | The edit log is the only precise record of what Claude changed, and lint feedback must never trap Claude in a loop. | stated | D00019 |
| hooks-29, hooks-30, hooks-31, hooks-32, hooks-33, hooks-34, hooks-35, hooks-36, hooks-37, hooks-38, hooks-39, hooks-40, hooks-41, hooks-42 | The stop check must be precise, fast and never nag twice for the same edits. | stated | D00019 |
| hooks-43, hooks-44, hooks-45, hooks-46, hooks-47, hooks-48, hooks-49, hooks-50, hooks-51, hooks-52, hooks-53, hooks-54, hooks-55, hooks-56, hooks-57, hooks-58, hooks-59, hooks-60, hooks-61, hooks-62, hooks-63, hooks-64 | Restrictions that agent frontmatter cannot express must be enforced by one place that is easy to audit. | stated | D00020 |
| hooks-F1, hooks-F2, hooks-F3, hooks-F4 | The hook registration, the phrase for unchanged blueprints and the exit-code behavior are user mandates. | stated | D00055 |
| hooks-65 | A project can be reached under more than one path name (links, junctions, Git Bash drive forms); the guard must not call the project's own files foreign. | stated | D00105 |
| hooks-66 | Planned rules are the normal result of resolve; reminding about them after a spec edit is noise. | stated | D00112 |
| hooks-67 | The review loop needs a place that is not the inbox and that no other agent can change. | stated | D00116 |
| hooks-68 | Waiting for a background agent is not a stop; a broken loop must still end. | stated | D00120 |
| hooks-69 | The session line costs tokens in every session and must say only what matters; a change made without a question must be visible. | stated | D00123 |
| hooks-70 | The skeleton step has to create the test runner that is protected afterwards; without this a rebuild can never get past it. | stated | D00127 |
| hooks-71 | Changes must reach other systems also when a hook wrote them; everything else keeps working offline. | derived | D00136 |
| hooks-72, hooks-73 | Only trusted code owners change the settings, so a second confirmation of a reviewed change adds work without protection. | stated | D00138 |
| hooks-74 | A hook runs on every edit and must not be felt as a delay. | derived | D00144 |

## Out of scope
Running tests, calling a model, reading git, editing code, and analysing shell commands completely.

## Open points
The specification says the stop check continues with the blueprint check for any run status other than running, and also that the blueprint check is skipped while a run exists; the stricter reading (skipped only while running) is used and should be confirmed.
