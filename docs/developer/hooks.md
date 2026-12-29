# Hooks

The plugin registers exactly four hooks in `hooks/hooks.json`. All of them call the same program: `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber" hook <name>`. The code is in `scripts/sdd_amber/hooks/`.

```
Claude Code event          matcher                                     command                timeout
SessionStart               -                                           hook session-start     10 s
PreToolUse                 Write|Edit|MultiEdit|NotebookEdit|          hook pre-tool          10 s
                           Read|Grep|Glob|Bash
PostToolUse                Write|Edit|MultiEdit|NotebookEdit           hook post-edit        150 s
Stop                       -                                           hook stop              10 s
```

The commands are shell-form with the plugin path in double quotes (D00055). No hook is registered in skill or agent frontmatter, because plugin agents ignore `hooks`. The timeouts are limits, not targets.

## Contract

**Input.** Claude Code sends JSON on stdin. The fields the hooks use:

| Field | Used by |
|---|---|
| `cwd`, `session_id`, `hook_event_name` | all |
| `tool_name`, `tool_input` (`file_path`, `notebook_path`, `command`, `path`, `pattern`) | pre-tool, post-edit |
| `agent_id`, `agent_type` | pre-tool (guard policy C) |
| `stop_hook_active`, `last_assistant_message` | stop |

**Output.**

| Hook | Allowed output |
|---|---|
| session-start | at most one line of plain text on stdout (becomes context) |
| pre-tool | nothing, or `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}`. It **never** returns `allow`, so the user's permission settings stay in charge. |
| post-edit | nothing, `{"decision": "block", "reason": ...}` for lint problems, or `additionalContext` notes |
| stop | nothing (allow), or `{"decision": "block", "reason": ...}` |

**Exit codes.** `0` for every decision, also for blocks (the block is in the JSON). `1` with one line on stderr for an internal error (Claude Code treats it as non-blocking). **Never `2`**: exit code 2 would block, and a hook must not break a session (rule hooks-3). Output is limited to 9,000 characters (the platform limit is 10,000; D00047).

**What every hook does first.** It finds the blueprint: the nearest directory with `.amber/amber.json`, starting at the `cwd` of the hook input and falling back to `CLAUDE_PROJECT_DIR`. No blueprint, a broken `amber.json` or a `formatVersion` higher than the plugin supports: exit 0, no output. A switch in `amber.json` → `hooks` (`sessionStart`, `stopCheck`, `testGuard`) turns a behavior off.

**No hook** calls a model or performs a git write. After its own output a hook (never the guard) may deliver changed documents to active notification targets, for at most 3 seconds. Writes go only to `.amber/.state/` (exception: the formatter of lint-on-edit changes the edited file).

## Fast path and launcher

`bin/sdd-amber` is a POSIX shell script. For `hook ...` it works before Python starts:

```mermaid
flowchart TD
  H["hook NAME"] --> B{"blueprint above<br/>CLAUDE_PROJECT_DIR or PWD?"}
  B -- no --> X["exit 0"]
  B -- yes --> T{"pre-tool with Read, Grep,<br/>Glob or Bash?"}
  T -- no --> P
  T -- yes --> F{"no run state, no .lock-tests<br/>and no amber- in the input?"}
  F -- yes --> X
  F -- no --> P{"Python 3.9 or newer?<br/>python3, python, py -3"}
  P -- "none (session-start prints one line)" --> X
  P -- found --> R["python -m sdd_amber hook NAME"]
```

`hooks/dispatch.py` handles `hook` before argparse and the command registry are loaded (D00089), which keeps start-up small. The test-only variable `SDD_AMBER_PYTHON_CANDIDATES` replaces the interpreter list (`|` separated).

Without Python, a normal subcommand prints `sdd-amber needs Python 3.9 or newer on PATH` and exits 2; a hook exits 0 silently, except `session-start`, which prints that line once.

## Time budgets and measured timings

The design targets were: no blueprint under 50 ms, `pre-tool` and `post-edit` under 300 ms, `stop` and `session-start` under 1 s. Measured on the development machine (Windows 10, Git Bash, starting a process costs about 120 ms):

| Hook / case | Measured | Note |
|---|---|---|
| no blueprint (shell only) | ~150 ms | shell start dominates; below target not reachable on Windows |
| `pre-tool`, fast exit | ~190 ms | |
| `pre-tool`, guard runs (via launcher) | ~550 ms | interpreter probe dominates |
| `stop` | ~440 ms | |
| `post-edit` (no lint) | ~450 ms | |
| `session-start` | ~700 ms | |

On Linux and macOS the numbers are lower. Review rule hooks-9 records that the 50/300 ms targets are not reached here.

## `session-start`

Prints at most one line, only the parts that apply, separated by ` · `:

```
sdd-amber: 3 open inbox items (2 unanswered questions) · 4 planned rules · blueprint format outdated, run /sdd-amber:migrate · project commands not trusted, run "sdd-amber trust" · rebuild in progress: 3 green (fees) · implement paused: run /sdd-amber:implement to resume
```

When the plugin is newer than the blueprint, the hook first migrates it (`migrate/auto.py`, waits at most 3 seconds for the write lock) and the line starts once with `blueprint updated to the installed plugin (backup .amber/.state/backup-…)`. The part "blueprint format outdated" appears only when that was not possible.

It also deletes `edits-*.json` older than 7 days from `.amber/.state/`, and regenerates `inbox/status.json` and `status.json`. The open-item count comes from the inbox summary; `status.json` is written without the git listing (D00091).

## `post-edit`

Runs after `Write`, `Edit`, `MultiEdit`, `NotebookEdit`.

1. **Edit log.** Appends the project-relative path to `.amber/.state/edits-<session_id>.json`. Files outside the project are ignored.
2. **Inbox status.** An edit under `.amber/inbox/` regenerates `inbox/status.json`.
3. **Lint on edit**, only if `lintOnEdit` is `true`, the commands are trusted, and the file is inside the project, outside `.amber/`, and matches a `lintRules` glob (first match wins):
   - runs `format`, then `lint`, each without a shell and with a 60 s limit;
   - non-zero exit of the linter → `{"decision": "block", "reason": <output>}`, cut to 4,000 characters;
   - formatter changed the file → note "The file was reformatted; read it again before the next edit.";
   - a missing tool or a timeout is a **note**, once per session, not a lint failure; a formatter failure counts as a lint problem (D00090).

**Loop protection.** `.amber/.state/lint-<session>.json` counts consecutive failures per file. From the **fourth** consecutive failure the hook stops blocking and adds: "Linting still fails for `<file>`. Stop retrying, record the problem in `.amber/inbox/` and continue." A success resets the counter.

## `stop`

Runs when Claude is about to finish a turn. It answers: *did Claude edit code of an area without touching that area's blueprint?* No git, no tests. It uses the edit log.

```
1  no blueprint / stopCheck false / format too new        -> allow
2  a run (rebuild or implement) has state "running"
     progress marker = step number + ticked rules
     marker differs from .amber/.state/stop-progress.json
       (or no previous block this turn)                    -> block "A run is in progress ... sdd-amber <kind> next"
     marker same as at previous block, step handed out
       with `next` and the run not stalled                 -> allow, run keeps running (an agent works, D00120)
     marker same as at previous block otherwise            -> allow, pause the run "stopped without progress"
   other run states: continue with step 3
3  stop_hook_active is true                                -> allow
4  edit log empty                                          -> allow
5  last_assistant_message contains "Blueprint unchanged:"  -> clear log, allow
6  map paths to areas (areaPaths, else folder-name fallback);
   tests, docs/ and files outside every area are ignored;
   an area is covered if the log has a path under .amber/behavior/<area>/ or .amber/inbox/
7  collect planned rules of touched areas, and rules without an audit event
8  clear the edit log
9  uncovered areas or planned rules -> block with the matching texts, else allow
```

While a run is running the hook also clears the edit log (D00088): the run's own edits are its business. Claude Code ends a turn itself after 8 consecutive Stop blocks. The state stays on disk; the next `/sdd-amber:implement` or `/sdd-amber:rebuild` resumes, and `session-start` says a run is paused.

**Known limitation.** Edits made through shell commands (`sed -i`, generators, `python -c`) are not in the edit log. The reminder cannot see them.

## `pre-tool`: the guard

One hook enforces every write and read restriction. Code: `hooks/guard/` (`context.py`, `policies.py`, `bash.py`, `shell.py`). `evaluate(root, config, data)` returns a deny reason or `None`.

"Write" means `Write`, `Edit`, `MultiEdit`, `NotebookEdit`. Policies are checked in order A, B, C, D; the first deny wins.

### A. Script-owned files (always)

Writes are denied to:

```
.amber/.guard-canary        .amber/.state/**           .amber/rebuild-state.json
.amber/rebuild-progress.md  .amber/.lock-tests         .amber/inbox/status.json
.amber/status.json          .amber/progress.json       .amber/audit/**
every .amber/**/decisions/index.md
```

The reason names the command to use instead ("generated file; run `sdd-amber index`").

**Exceptions (decisions D00100, D00101).** Two paths inside `.amber/.state/` stay writable:

| Path | Why | Who |
|---|---|---|
| `.amber/.state/audit-draft-source.md` | path A of `audit new`: the model writes the prompt source here; `audit new` deletes it | main conversation and `amber-resolver`; denied while a run is running |
| `.amber/.state/work/**` | resolver work files | main conversation and `amber-resolver`; the main conversation is covered by policy D during a run |

Every other agent, plugin or not, stays denied. Shell commands that write these files are judged the same way.

### B. Test protection

Active when `.amber/.lock-tests` exists and `hooks.testGuard` is not `false`. One path or glob per line; **an empty file locks everything under `testPaths`**. Writes to locked files are denied. A rebuild maintains the file; users use `sdd-amber lock-tests on|off` (`off` is refused during a rebuild). An `implement` run adds only its own lines and removes only those.

### C. Plugin agents

Applies when `agent_type` (after the last `:`) starts with `amber-` **and** `agent_id` is present (D00042: a main thread started with `claude --agent sdd-amber:amber-x` has no `agent_id` and counts as the main conversation, D00092).

| Agent | May write |
|---|---|
| `amber-extractor`, `amber-reviewer` | `.amber/inbox/**` |
| `amber-judge` | `.amber/layers/tech/comparisons/A*/scores-*.json` |
| `amber-verifier` | `.amber/inbox/**`, `.amber/rebuild-verdicts.json` (only the verifier; D00093) |
| `amber-resolver`, `amber-architect` | `.amber/**` except policy A and the verdict file |
| `amber-test-writer` | unlocked files under `testPaths`; `.amber/inbox/**` |
| `amber-implementer` | the project and `.amber/inbox/**`; not `testPaths`, locked files, the rest of `.amber/`; `rebuild.protectedPaths` only in a running rebuild until its skeleton step is done (D00127) |

Writes outside the project are denied for plugin agents. An unknown `amber-*` agent may not write. Git write operations in Bash are denied for all plugin agents.

### D. Run in progress

Active when `rebuild-state.json` or `.state/implement-state.json` has state `running` (an unreadable state file counts as "no run").

- The main conversation and non-plugin agents may write only `.amber/inbox/**`. Reason: "During a run only the agent named by `sdd-amber <kind> next` writes files." The user can `pause` the run.
- Rebuild only: from the end of the skeleton step `.amber/amber.json` and `rebuild.protectedPaths` are denied for everyone.
- Rebuild only, old code (`source`): never written. `Read`, `Grep`, `Glob` under `source` are denied for everyone except `amber-architect` when `old-code: reference-only`; denied for everyone when `old-code: none`.
- Git write operations in Bash are denied for everyone.

The guard reads run state and the test lock directly from the files (D00095). The switch `hooks.testGuard: false` covers policies B and C.

### Bash commands: best effort

The guard splits a Bash command into simple commands (`shell.py`: quotes, `&&`, `||`, `;`, pipes, subshells, `$( )`, backticks, `bash -c`, `sh -c`, `eval`, `cmd /c`, `powershell -Command`) and judges each by its **write targets** with the same policies (D00094). It denies when a command (1) is a git write where git writes are denied, (2) writes a protected path, or (3) reads the old code where that is denied.

**Limits (copied from the guard docstring).** The file tools are checked exactly; Bash commands only approximately.

- Variables are not expanded (`$X/file`; only a fixed folder before the variable is checked). Aliases, functions, `~user` and brace expansions are not resolved.
- `cd` inside subshells is not followed.
- Files written by programs are not seen: `python -c`, `node -e`, build tools, test runners, editors, archive tools.
- Script files run by `bash x.sh` are not analysed.
- Unknown git subcommands (including aliases) are treated as writes.
- A protected path is detected only as the target of a writing construct: redirection, `tee`, `sed -i`, `rm`, `mv`, `cp`, `install`, `ln`, `touch`, `truncate`, `dd of=`, `find -delete`.
- The old-code folder is detected when a word of the command resolves into it or the command text contains it.

**Defence in depth.** Everything the guard cannot see is caught afterwards by the fingerprint and protected-hash checks in the run gates, and by the guard canary at the start of a run.

### Canary

A rebuild's `0 setup` tells the orchestrator to write `.amber/.guard-canary`. The guard must deny it. If the file exists afterwards, hooks are not active: the CLI deletes it and the run stops with an explanation. `implement start` no longer does this (D00107): the run must not show hook errors to the user.

### Paths and links

The guard compares written path forms first (Git Bash `/c/...`, `C:\\...`, `C:/...`, relative paths against the hook cwd). When a path looks outside the project, both sides are compared again after resolving symbolic links and junctions, so a project reached through a linked folder is still the project (D00105).

## Windows notes

- Hook paths arrive with backslashes. The guard normalises to forward slashes and compares case-insensitively on Windows (`platform/paths.py`; Git Bash forms like `/c/...` are handled).
- Hooks stay shell-form with a quoted launcher path. Claude Code runs them in Git Bash when it is installed, else PowerShell, where a command starting with a quoted path is a parse error (non-blocking). `bin/sdd-amber.cmd` is for interactive use; exec-form hooks need a real executable, not a `.cmd` shim.
- `python` may be a Microsoft Store stub. The launcher accepts an interpreter only if the version check succeeds.
- Python writes no `.pyc` files into the plugin folder (`PYTHONDONTWRITEBYTECODE=1`) and uses UTF-8 (`PYTHONUTF8=1`).

## Exec bit

`bin/sdd-amber` must be executable in git, or Claude Code cannot start it on Linux and macOS. Setting it is a git write, which the plugin never does. The repository owner runs once:

```
git update-index --chmod=+x bin/sdd-amber
```

## Testing hooks

Tests are in `tests/test_hooks.py` (launcher, never exit 2, no-ops) and `tests/test_guard.py` (every policy, Windows paths, Bash cases, both forms of `agent_type`). See [testing.md](testing.md).
