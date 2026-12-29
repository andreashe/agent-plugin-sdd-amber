# Architecture

This page explains how sdd-amber is built: the parts, who owns what, how data flows, and where the implementation differs from the original instructions. The platform facts the design rests on are in "Verified platform facts" at the end.

## Overview

```
 user / other system
        |
        |  /sdd-amber:<skill>                       claude -p "/sdd-amber:<skill>"
        v
 +----------------+   Agent tool    +------------------+
 |  skills/*.md   |---------------->|  agents/*.md     |
 |  (model loop)  |  model alias    |  (one job each)  |
 +-------+--------+                 +--------+---------+
         |  Bash: sdd-amber <cmd>            |  Bash / Write / Edit
         v                                   v
 +--------------------------------------------------------------+
 |  bin/sdd-amber  ->  python -m sdd_amber  (scripts/sdd_amber) |
 |  deterministic CLI: parse, validate, gates, state machines   |
 +------+-----------------------------+-------------------------+
        ^                             |
        | hook <name>                 |  reads / writes (atomic)
 +------+-----------+                 v
 |  hooks/hooks.json|        +---------------------------+
 |  4 hooks         |        |  .amber/  (the blueprint) |
 |  (guard, stop,   |<------>|  spec.md, decisions/,     |
 |   post-edit,     |        |  inbox/, audit/, state    |
 |   session-start) |        +---------------------------+
 +------------------+
```

Three kinds of code work together:

| Part | Lives in | Does what | Never does |
|---|---|---|---|
| **Skills** | `skills/<name>/SKILL.md` | Short instructions for the main conversation: ask the user, start agents, call the CLI. | Decide which rebuild step is next. Edit decision indexes by hand. |
| **Agents** | `agents/amber-*.md` | One job each in a fresh context (extract a chunk, write tests, score variants). | Ask the user. Write outside their area. Commit. |
| **CLI + hooks** | `scripts/sdd_amber/` | All deterministic work. One program, one parser for the blueprint. | Call a model. Use the network outside `notify/`. Run a git write. |

## Principles

1. **Deterministic work goes into the CLI, judgment goes to the model.** Parsing, numbering, hashing, running tests, deciding "passed or failed", computing status and scores are code. Reading code, writing a rule in new words, designing a variant are model work.
2. **The model never moves a state machine.** A rebuild or an `implement` run is a list of steps stored on disk. The model calls `next`, does the step, calls `advance`. The CLI runs the gate and decides.
3. **Files are the interface.** Markdown for people, JSON (with JSON Schema) for programs. Everything a skill needs survives context compaction because it is on disk.
4. **A hook never breaks a session.** No blueprint, no Python, a broken `amber.json`, an internal error: do nothing. Hooks never exit with code 2.
5. **No git writes, no installs, no network except `notify/`** (delivery of changed documents to targets the user switched on, D00132). Python 3.9+ standard library only. The user commits.
6. **Plugin files are read-only at runtime.** State goes into the project (`.amber/.state/`), never into the plugin folder.
7. **A check that could not run is never "passed".** Results are `pass`, `fail` or `unverified`.

## Skills that run without the user

The `README.md` lists only the skills a user has to type. The others are started by something else most of the time; `resolve` is started both ways. `disable-model-invocation: true` means that only the user can start the skill.

| Skill | Started by | `disable-model-invocation` | Not the same as |
|---|---|---|---|
| `architect` | Claude on a trigger T1-T5 (rulebook), and `resolve` through the Skill tool | `false` | the steps `variants` and `judge` of a rebuild: they use the same agents and `sdd-amber arch`, but not the skill |
| `review` | Claude after a larger feature, or the user | `false` | the review steps of `implement` and `rebuild`: they start the agent `amber-reviewer` directly |
| `release` | `implement` and `rebuild` through the Skill tool when a run is `done` (and no area is blocked), or the user | `false` | - |
| `resolve` | the user, or `implement` through the Skill tool when a new wish or an answered question waits (`preflight` → `resolveFirst`; rules implement-36 to implement-39) | `false` | - |
| `migrate` | the user only, after a message says that the automatic migration was not possible | `true` | the automatic migration (`migrate/auto.py`) at session start and in `preflight`: it does not use the skill |

When you change this, keep `when_to_use` in the skill, this table and [skills-reference.md](../user/skills-reference.md) in step.

## Package map

`scripts/sdd_amber/` is one Python package. Each module folder belongs to one area of the plugin's own blueprint (decisions D00057 and D00064). Commands register themselves; the dispatcher finds `scripts/sdd_amber/<module>/commands.py` and `cli/commands/*.py` without a central list (see [scripts.md](scripts.md)).

| Module | Responsibility | Blueprint area |
|---|---|---|
| `cli/` | argparse dispatcher, command registry, `rules promote`, `preflight`, `validate`, `index`, `decision`, `status` entry points | api |
| `machine/` | JSON output form, references (`rule:fees-7`), `get`, `export`, `last-run`, `log.jsonl`, minimal JSON Schema validator | api |
| `checks/` | `fingerprint`, `progress`, `api-diff`, `golden`, `lock-tests`; the shared `CheckResult` (D00064) | api |
| `blueprint/` | parsers and writers of every `.amber/` file, validation, index generation, decision allocation | data |
| `platform/` | atomic writes, paths, globs, process execution without a shell, JUnit, test evaluation | integrations |
| `init/` | `init-blueprint`, `area add`, `layer add`, `detect`, `CLAUDE.md` reference blocks | init |
| `presets/` | `presets list`, `presets install`, preset sources | presets |
| `extract/` | `inventory` (chunk plan), `history-extract` | extract |
| `inbox/`, `audit/` | inbox status, answers, numbering, `request.json`; audit events and index, wording checks, coverage of wishes and requirements, evidence | resolve |
| `notify/` | delivery of changed documents to SQS, Kinesis, Amazon MQ and REST; the runtime session | notify |
| `status/` | `status` text, `status.json`, `nextAction` | status |
| `release/` | `changelog` and `--apply` | release |
| `migrate/` | format migrations with backup | migrate |
| `rebuild_config/` | `rebuild.md` parser, `rebuild config`, `rebuild export`, `rebuild import`, aspects | rebuild-config |
| `runs/` | the shared run engine: step objects, state files, `progress.json`, history, live views | rebuild |
| `rebuild/` | step list, gates, verification, restore of rule status | rebuild |
| `implement/` | step list, gates, scope and preconditions, test lock of a run, review loop, test strength check | implement |
| `arch/` | architecture comparison: variants, metrics, scoring, record | architect |
| `hooks/` | the four hooks; `hooks/guard/` holds policies A-D and the Bash reader | hooks |

Other top-level folders:

| Folder | Content |
|---|---|
| `bin/` | `sdd-amber` (POSIX launcher) and `sdd-amber.cmd` |
| `hooks/hooks.json` | the four hook registrations |
| `templates/blueprint/`, `templates/records/` | skeleton of `.amber/` and record templates |
| `templates/schemas/` | JSON Schemas of every JSON file and `--json` output |
| `presets/` | built-in presets (`docs-split`, `linting`) |
| `examples/club-manager/` | complete example project with its own blueprint |
| `.amber/` | the plugin's own blueprint (dogfooding) |
| `tests/` | unit tests and `run.py` |

## Data flow of the main workflows

### Feature, path A (direct prompt)

```mermaid
flowchart TD
  U["user prompt"] --> R["main conversation: overview.md,<br/>pick the area, read its spec.md"]
  R --> T{"trigger T1-T5?"}
  T -- yes --> AR["skill architect"] --> W
  T -- no --> W["rule (planned) and rationale"]
  W --> D["decision new<br/>(when a choice was made)"] --> E["audit new"]
  E --> RED["tests red"] --> GR["code green"] --> P{"rules promote:<br/>tests pass?"}
  P -- no --> GR
  P -- yes --> I["implemented"] --> S{"Stop hook: code edited,<br/>blueprint not?"}
  S -- "yes: remind once per turn" --> R
  S -- no --> X["end of the turn"]
```

### Feature, path B (inbox, then implement)

```mermaid
flowchart TD
  W["requests.md"] -- "inbox take-requests" --> N["request-DATE-N.md"]
  N --> R["skill resolve: agent amber-resolver<br/>atomic requirements, readiness check"]
  R -- "only the user can know" --> Q["questions.md"]
  Q -- "user answers, or inbox answer" --> R
  R -- "Architecture trigger, or<br/>structural choice it cannot rank" --> A["skill architect"]
  A -- "decision exists" --> R
  R --> P["rules (planned), audit event"]
  P --> I["skill implement"]
  I -- "no arguments and preflight says resolveFirst" --> R
  I --> L["per area: red, green, promote"]
  L --> D["docs, then review and fix loop"]
  D --> E["skill release"]
```

Every step of `implement` is `next`, agent, `advance` (gate). The steps and agents are in [scripts.md](scripts.md#implement).

### Rebuild

```mermaid
flowchart TD
  subgraph OLD["Old project"]
    X["skill rebuild-export<br/>rebuild export"]
  end
  subgraph NEW["New project, own session"]
    I["skill init"] --> M["skill rebuild-import: one question<br/>rebuild import writes rebuild.md, choices.md,<br/>rules become planned"]
    M --> R["skill rebuild<br/>loop: rebuild next, agent, rebuild advance"]
    R --> L["skill release"]
  end
  X -- "copy .amber/rebuild/export/<br/>into .amber/rebuild/import/" --> M
```

The steps of the loop, their agents and gates are in [scripts.md](scripts.md#rebuild).

### Machine control

```
external system --reads--> status.json / inbox/status.json / audit/index.json / progress.json
                --acts---> sdd-amber inbox answer | inbox add | pause ...   (no model)
                --starts-> claude -p "/sdd-amber:resolve --answers f.json"  (model)
                --reads--> .amber/.state/last-run/<skill>.json
```

## Deviations from `build-instructions-v2.md`

Where the implementation does something other than the instructions, a decision record says why. All records are in the decision indexes under `.amber/behavior/*/decisions/` and `.amber/layers/*/decisions/`; open one with `sdd-amber decision show D000nn`.

### From the platform check (B01)

| ID | Deviation |
|---|---|
| D00042 | `agent_type` is plugin-namespaced (`sdd-amber:amber-x`) and also set for `--agent` main threads. The guard matches the part after the last `:` and uses `agent_id` to detect a subagent. |
| D00043 | `AskUserQuestion` limits (4 questions, 4 options, header 12 characters) drive the batching rules. |
| D00044 | Agent prompts call the launcher by absolute plugin path (`bin/` in subagents is undocumented). The exec bit is set by the user (`git update-index --chmod=+x`). |
| D00045 | Minimum Claude Code version is **2.1.353** (instead of 2.1.323) and `plugin.json` declares it in `engines`. |
| D00046 | Marketplace file for the same repository, with a `description` so `--strict` passes. |
| D00047 | Hook output stays below 9,000 characters (the limit is 10,000). |
| D00048 | Stop-block loop protection stays as designed. |
| D00049 | Headless invocation: never `--bare`, wait ceiling for background agents. |
| D00050 | `allowed-tools` clears after the invoking turn: do not rely on it in multi-turn skills. |
| D00051-53 | AgentCore example: `setting_sources=["project"]`, ARM64 container, pinned Bedrock models. |
| D00054 | History extraction finds transcripts by hook path, session ID or documented encoding. |
| D00055 | Hooks are shell-form with a quoted absolute launcher path. |
| D00056 | Documentation says the plugin targets Claude Code only. |

### From the build

| ID | Deviation |
|---|---|
| D00057 | Mapping of areas to source paths of the plugin's own blueprint (module map above). |
| D00058 | The plugin's own `docs` and `linting` layers follow the built-in presets. |
| D00059 | Order of `nextAction` in `status` (not given in the instructions). |
| D00060 | The README layer description is the first sentence of the layer purpose. |
| D00061 | Skills write their result through `sdd-amber last-run` (new subcommand). |
| D00062-63 | Details of audit events and inbox commands the instructions left open. |
| D00064 | Checks live in a shared `checks/` package under the api area. |
| D00065 | `SDD_AMBER_HOME` overrides `~/.amber`. |
| D00066 | Fingerprints are stored in `.amber/.state/fingerprints.json` (local state). |
| D00067 | Chunk IDs are area-based (`<area>-<nn>`). |
| D00068 | A missing migration step blocks the migration. |
| D00069-75 | Architecture comparison: metric anchors, cited-name rules, tie margin, state machine, supersede links, knock-out reports, audit event timing. |
| D00076-82 | Rebuild: fingerprints mirrored in `rebuild-state.json`, seed state (today written by `rebuild import`, D00121), optional steps always listed, verdict file and repair step, restart through `rebuild resume`, per-rule regressions, plain layer IDs in the JSON form. |
| D00083-86 | Implement: readiness detection, scope selection, own lock entries, baseline of passing tests, assumptions counted by changed files. |
| D00087-91 | Hooks: stop-progress marker, edit log cleared during a run, hooks skip the registry, lint failure handling, session line from the inbox summary. |
| D00092-96 | Guard: `--agent` main thread, verdict file in policy C, Bash judged by write targets, direct state reads, `implement start` canary check (removed by D00107). |
| D00097 | Inbox `source` values `implement` and `architect` added. |
| D00098 | `resolve` archives the chunk plan `extract-plan.md`. |
| D00100-101 | Guard exceptions for `.amber/.state/audit-draft-source.md` and `.amber/.state/work/**`; resolver work files live there (replaces D00099). |

### Differences without a new decision

- **Time budgets** of hooks (50 ms / 300 ms) are not reachable on the test machine, where starting a process costs about 120 ms. See [hooks.md](hooks.md).
- **Build order** of a rebuild is approximate: `data` first, then overview order, `api` and `integrations` last. The overview has no dependency data.
- **Fixed requirement** `api-F14` lists all subcommands; the original instructions lacked `last-run` and `phase step`.

## Verified platform facts

- **Date:** 2026-12-21
- **Claude Code version checked:** 2.1.353 (`claude --version`). `claude plugin validate` accepted a scratch plugin with the manifest, skill, agent, hooks and `bin/` layout of this design (with `engines`) under `--strict`.
- **Method:** the official documentation at https://code.claude.com/docs (pages cited below), the local `claude --help`, `claude plugin --help`, `claude plugin validate --help`, one headless smoke test (`claude -p "/sdd-amber:demo hello" --plugin-dir <scratch> --output-format json`) and, for V9, the AWS AgentCore docs, PyPI metadata of `claude-agent-sdk`, and the Agent SDK docs.
- **Result column:** `holds` = the document's statement is confirmed; `differs` = the documentation says something else or more; `not documented` = the docs are silent, the stated fallback applies. A note in brackets says what was *not* re-read.
- Base URLs: `CC` = https://code.claude.com/docs/en, `AWS` = https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide.

| # | Item | Result (holds / differs / not documented) | Evidence (URL) | Consequence |
|---|---|---|---|---|
| 1 | 0.1 Plugins: manifest `.claude-plugin/plugin.json`, only `name` required, components at plugin root, `version` pins updates, marketplace copy to cache and no files outside the plugin, `CLAUDE.md` at plugin root not loaded, install scopes | holds. The manifest is even optional; `claude plugin validate` warns on a root `CLAUDE.md`. Unknown top-level manifest fields are stripped and reported as a warning (an error under `--strict`). | CC/plugins/manifest-reference (Fields, Standard layout), CC/plugins/components, CC/plugins/create-marketplace (`--scope user\|project\|local` in `claude plugin marketplace add`) | None. Keep only documented manifest fields so `--strict` passes. |
| 2 | 0.1 `${CLAUDE_PLUGIN_ROOT}`: substituted in hook commands, skill/agent Markdown bodies and `allowed-tools` of plugin skills; exported as env var to hook processes only, not to the Bash tool | holds. Additionally exported to MCP/LSP processes; also `${CLAUDE_PLUGIN_DATA}` (survives updates) and `${CLAUDE_PROJECT_DIR}` exist. On Windows the substituted path has forward slashes (`C:/Users/...`) in shell-form hooks; native backslashes only in exec-form and PowerShell hooks. Confirmed in the smoke test (skill body showed `C:/Users/...`). | CC/plugins/manifest-reference#environment-variables, CC/plugins/troubleshooting (forward slashes on Windows) | Hook commands must wrap the variable in double quotes (validate warns otherwise). Never write into the plugin root; `${CLAUDE_PLUGIN_DATA}` is available if a later block needs plugin-owned persistent state (none planned). |
| 3 | 0.1 Local testing `claude --plugin-dir`, `claude plugin validate <path> [--strict]`, `/reload-plugins` | holds. `claude plugin validate` also has `--json` and `--profile directory` (extra directory-catalog checks such as README and icon; optional for this project). `claude plugin init`, `details`, `tag`, `eval` exist. | local `claude plugin validate --help`; CC/plugins/create-marketplace | B20 may use `validate --json` for machine-readable CI output. Name `sdd-amber` passes the reserved-name check (reserved: names starting `claude-`/`anthropic-` etc.). |
| 4 | 0.1 Skills: `skills/<name>/SKILL.md`, invoked `/sdd-amber:<name>`, frontmatter `name`, `description`, `when_to_use`, `argument-hint`, `disable-model-invocation`, `allowed-tools`, all optional, description+when_to_use cut at 1,536 chars, `SKILL.md` under 500 lines | holds. More fields exist (`arguments`, `user-invocable`, `disallowed-tools`, `model`, `effort`, `context`, `agent`, `background`, `hooks`, `paths`, `shell`); unknown fields are silently ignored. | CC/skills, CC/plugins/components#skills | None. The validator does not flag unknown skill fields, so the plugin's own `validate` test must check them. |
| 5 | 0.1 `disable-model-invocation: true`; `allowed-tools` grants without prompt, does not restrict, syntax `Bash(sdd-amber *)` | holds, with a limit: in the main conversation the grant **clears when the user sends a message after the invoking turn ends**. In auto mode the classifier can still block a listed command. | CC/skills (allowed-tools section) | Multi-turn skills (`resolve`, `rebuild`) cannot rely on `allowed-tools` for later turns; `docs/user/configuration.md` must recommend the permanent rule `Bash(sdd-amber *)` (already planned in 4.4). Decision proposal P9. |
| 6 | 0.1 After auto-compaction only the first 5,000 tokens of each invoked skill (25,000 combined) are re-attached | holds. Newest skills first, oldest dropped; skill *descriptions* are rebuilt after compaction (needs 2.1.304+). | CC/skills (compaction), CC/context-window#what-survives-compaction | None. Critical instructions at the top of `SKILL.md`; state on disk. |
| 7 | 0.1 `context: fork` runs in a subagent; subagents cannot ask the user | holds (`AskUserQuestion` is removed from every subagent, even if listed in `tools`). A forked skill runs in the background by default (`background: false` to wait). | CC/skills, CC/sub-agents | Plugin still does not use `context: fork`. |
| 8 | 0.1 Subagents: `agents/<name>.md`, required `name`+`description`, addressed `sdd-amber:<name>`; `hooks`, `mcpServers`, `permissionMode`, `initialPrompt` ignored; supported `name`, `description`, `tools`, `model`, `maxTurns` | holds. Supported set is larger (`effort`, `disallowedTools`, `skills`, `memory`, `background`, `omitClaudeMd`, `isolation`, `color`, `autoCompactWindow`). `name` must not contain `:` and a name over 256 characters is ignored. | CC/sub-agents (Plugin subagents), CC/plugins/components#agents | None. |
| 9 | 0.1 `tools` cannot restrict Bash by pattern, nor writes by path; a `PreToolUse` hook must enforce paths | holds. Even `disallowedTools: Bash(git push *)` removes the whole tool. | CC/sub-agents (Tool restrictions) | Guard hook stays the only path enforcement. |
| 10 | 0.1 Model per invocation: Agent tool `model` parameter (alias only) > agent frontmatter (incl. `inherit`) > `CLAUDE_CODE_SUBAGENT_MODEL` > calling conversation; `..._FORCE=1` and `availableModels` override | holds. Aliases `sonnet`, `opus`, `haiku`, `fable`; while `..._FORCE` is on, Claude cannot pass a model. On Bedrock an unpinned alias resolves to Claude Code's built-in default (see V9d). | CC/sub-agents (Model resolution), CC/amazon-bedrock#4-pin-model-versions | None for the plugin; the AgentCore integration must pin models. |
| 11 | 0.1 Subagent context: Markdown body as system prompt, project `CLAUDE.md` loaded, no parent conversation, `AskUserQuestion` removed, background by default and parallel, prompts surface in the main session, plugin hooks fire inside subagents with `agent_id`/`agent_type` | holds. Detail: the body is the system prompt plus environment details; built-in Explore/Plan/`web-fetch` skip `CLAUDE.md`; default concurrency at least 20 (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`). | CC/sub-agents, CC/hooks#common-input-fields, CC/agent-sdk/claude-code-features | In `claude -p`, background subagents are waited for at most 10 minutes (see V8). |
| 12 | 0.1 Hooks: `hooks/hooks.json` with top-level `"hooks"`; events `SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`; `Stop` does not fire for subagents (no matcher); matcher = exact names or `\|` list, else unanchored regex | holds. `SubagentStop` is the separate event for subagents. Matcher: letters, digits, `_`, `-`, space, `,`, `\|` form an exact list (`,` also allowed); any other character makes a JavaScript regex, unanchored (`^...$` for whole match). [Stop matcher absence not re-read.] | CC/hooks, CC/plugins/manifest-reference#hooks | None. |
| 13 | 0.1 Hook stdin JSON: `session_id`, `cwd`, `hook_event_name`; `tool_name`/`tool_input` (`file_path` for Write/Edit/Read, `command` for Bash); Stop adds `stop_hook_active`, `last_assistant_message`; file paths absolute, backslashes on Windows | holds. `tool_input.file_path` is "always absolute"; on Windows "the path arrives with backslash separators, even when your hook runs under Git Bash". Extra fields: `tool_use_id`, `agent_id`, `agent_type`, `transcript_path`; Stop also gets `background_tasks`, `session_crons`. | CC/hooks (PreToolUse input, Stop, Windows paths) | B11 must normalise `\` to `/` before comparing paths. |
| 14 | 0.1 Exit 0 = JSON on stdout, exit 2 = blocking (stderr is the reason), other = non-blocking; deny formats; SessionStart stdout is context; 10,000 char cap; `stop_hook_active`; 8 consecutive Stop blocks; default timeout 600 s | holds. Details: over 10,000 characters the output is saved to a file and replaced by the path plus a 2,000-char preview (Claude does not open it). The Stop cap of 8 resets whenever Claude calls a tool; `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` raises it. Timeout default 600 s for command hooks (30/60 s for prompt/agent hooks). PostToolUse exit 2 only shows stderr (tool already ran). | CC/hooks (exit codes, output limits, Stop) | Hook output must stay below 10,000 characters, ideally below 9,000 (P6). |
| 15 | 0.1 Hook cwd not guaranteed project root; `CLAUDE_PROJECT_DIR`, `CLAUDE_PLUGIN_ROOT` env; Windows: Git Bash if installed else PowerShell | holds. `${CLAUDE_PROJECT_DIR}` = directory the session started in (worktree with `--worktree`). Hook field `shell` defaults to `bash`, or `powershell` on Windows without Git Bash. Exec form needs a real executable (`.cmd`/`.bat` shims are not executables). In PowerShell a shell-form command starting with a quoted path is a parse error, i.e. a non-blocking error (never exit 2). | CC/hooks (shell, exec form), CC/plugins/manifest-reference | Hooks stay shell-form with quoted `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber"`; the `.cmd` launcher is for interactive/PowerShell use, not for exec-form hooks (P14). |
| 16 | 0.1 Memory: `CLAUDE.md` under 200 lines, `@path` imports, root `CLAUDE.md` re-injected after compaction, HTML block comments stripped, `AGENTS.md` read only if no `CLAUDE.md`, bridge `@AGENTS.md` | holds (HTML-comment stripping not re-read). AGENTS.md: read natively only with Claude Code 2.1.277+, only when no `CLAUDE.md` **or `CLAUDE.local.md`** exists in the working directory or above; a `/config` setting "Project instructions" can change this. Imports do not reduce context. | CC/memory#agents-md, CC/context-window#what-survives-compaction, CC/memory#my-claude-md-is-too-large | None. |
| 17 | 0.1 Permission rules `Tool(specifier)`, e.g. `Bash(sdd-amber *)`; "don't ask again" stores a rule in `.claude/settings.local.json`; transcripts under `~/.claude/projects/...`, `cleanupPeriodDays` default 30 | holds (the exact file for stored rules and the minimum of `cleanupPeriodDays` not re-read; retention default 30 days and `CLAUDE_CONFIG_DIR` confirmed). Rule form confirmed (`Bash(git commit *)`: the space before `*` matters). | CC/permissions, CC/headless (rule examples), CC/sessions#where-transcripts-are-stored | None. |
| V1 | Everything in 0.1 still holds | holds, with the nuances in rows 1–17 | see rows | Follow the documentation where nuances apply; no row contradicts the design. |
| V2 | Exact value of `agent_type` in hook input for plugin agents | holds (now documented): "For subagents shipped by a plugin, the agent type is the plugin-scoped identifier such as `my-plugin:reviewer`, not the bare frontmatter name." No sample payload with a plugin agent is shown. `agent_type` is also set in main-thread hooks when the session runs with `claude --agent <name>`, and is an empty string for internal agents. | CC/hooks (agent_type, SubagentStart/SubagentStop) | Accept both forms (match on the part after the last `:`) as planned. Additionally use `agent_id` (present only inside a subagent) to tell subagent from a `--agent` main thread (P1). |
| V3 | `AskUserQuestion` limits | holds: 1–4 questions per call, 2–4 options per question, `header` max 12 characters, option `label` 1–5 words, optional `multiSelect`, automatic free-text `Other` row. Not available in subagents; denied in `dontAsk` mode; removed with `--permission-prompts none`; in `claude -p` offered only when a permission host exists (SDK `canUseTool` or a `PreToolUse` hook returning `updatedInput` with `answers`). | CC/agent-sdk/user-input#limitations, CC/agent-sdk/python#askuserquestion, CC/headless#turn-off-permission-prompts-in-unattended-runs, CC/hooks#allow-with-updatedinput | Batching rules of 5.0: at most 4 questions × 4 options, headers ≤ 12 chars, labels ≤ 5 words. Headless/unattended skill runs must take answers from `--answers`, never call `AskUserQuestion` (P2). |
| V4 | Bare `bin/` command found by Bash in main conversation, in subagents, on all platforms | not documented (subagents and Windows specifics). Documented: `bin/` is on the PATH "of the Bash tool's shell" while the plugin is enabled, after the user's own PATH entries; also found by the PowerShell tool outside the sandbox (not inside it). `chmod +x` is required. Windows: the Bash tool is Git Bash; an extensionless `sdd-amber` shell script is found there. Plugins with `bin/` are not installed on claude.ai/Cowork. Added in Claude Code 2.1.91 (per the 2026-W14 digest; not re-read in the changelog). | CC/plugins/components#executables, CC/plugins/manifest-reference (Standard layout) | Use the documented fallback where undocumented: skills may use the bare command (main conversation is documented); **agent prompts use `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber"`** (substituted in agent Markdown bodies, documented). The exec bit must be set in the repository (`git update-index --chmod=+x`, a git write the user performs) and tested on Windows (P3, P15). |
| V5 | `.claude-plugin/marketplace.json` schema for a same-repo marketplace | holds. Required: `name`, `owner` (`name` required), `plugins[]`; each entry needs `name` and `source`; `"source": "./"` points to the repository root (documented for publishing from the plugin repo); entry `name` must equal the manifest `name`; `description` is optional but its absence is a warning that fails `--strict` (tested). Local use: `claude plugin marketplace add ./path`, then `claude plugin install sdd-amber@<marketplace>`. Relative sources work only for git-hosted marketplaces, not for a bare URL to `marketplace.json`. Tested example passes `claude plugin validate . --strict`. | CC/plugins/publish#add-the-marketplace-file-to-your-repository, CC/plugins/marketplace-reference#top-level-fields, CC/plugins/create-marketplace, CC/plugins/troubleshooting | Write the marketplace file as in P5. `--plugin-dir` stays the quickest local method but is no longer the only one. |
| V6 | Transcript record format and directory-name encoding | differs (more is documented, format is explicitly unstable): stored at `~/.claude/projects/<project>/<session-id>.jsonl` where `<project>` is the working directory with non-alphanumeric characters replaced by `-` (names over 200 characters are truncated to 200 and a hash of the full path is appended). "The entry format is internal to Claude Code and changes between versions, so scripts that parse these files directly can break on any release." New: `CLAUDE_CODE_PROJECT_DIR_NAME` (with `CLAUDE_CONFIG_DIR`), `transcript_path` field in hook input, `claude -p --resume <session-id>`. Sessions made by `-p`/SDK are not in the picker. | CC/sessions#where-transcripts-are-stored | Keep the defensive rules of 8.4; prefer `transcript_path` (hook input) or a session-id lookup over reconstructing the encoded name; apply the documented encoding only as fallback (P13). |
| V7 | Minimum Claude Code version for all of 0.1; `engines` support | not documented as one number. Documented points: `bin/` on PATH 2.1.91; `engines` field 2.1.323 (versions 2.0.15–2.1.75 reject a manifest containing it with "Unrecognized key"; 2.1.76–2.1.322 are not stated); agent-view/other items irrelevant. No introduction version found for the Agent-tool `model` parameter, skill frontmatter fields, `claude plugin validate`, `agent_type` in hook input (changelog page only readable back to 2.1.345). Plugin `engines` **is** supported: `"engines": { "claude-code": ">=2.1.400" }` semver range. Tested: validate accepts it. | CC/plugins/manifest-reference (Fields table, `engines`), local `claude --version` 2.1.353 | Decision D00045 (orchestrator): the floor is raised to the tested version. `plugin.json` declares `"engines": { "claude-code": ">=2.1.353" }`; README and `docs/user/configuration.md` state "developed and tested with 2.1.353; minimum 2.1.353" (P4, superseded by D00045). |
| V8 | Headless `claude -p "/sdd-amber:<skill> <args>"` and `--output-format json` | holds. Documented: "User-invoked skills and custom commands work. To run one, start the prompt with `/skill-name`." Through `claude -p` only the first skill of the prompt is loaded, the rest of the line is its argument. Smoke test (2.1.353): `claude -p "/sdd-amber:demo hello" --plugin-dir <dir> --output-format json --max-turns 3 --permission-mode dontAsk` returned one JSON object with `type`, `subtype:"success"`, `is_error:false`, `result` (the final text), `session_id`, `total_cost_usd`, `num_turns`, `terminal_reason`, `permission_denials`; `${CLAUDE_PLUGIN_ROOT}` was substituted. Caveats: **`--bare` skips plugin hooks** (also with `--plugin-dir`), so never use it for sdd-amber runs; `-p` starts in Manual mode (2.1.302+) so allow rules or `--permission-mode` are needed; a `-p` run waits for background subagents only until a 10-minute idle ceiling (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`, `0` = no ceiling), then exits 0 with a warning on stderr; `earlier_results[]` (2.1.353+) holds text of earlier turns; check `is_error` before `result`. | CC/headless (all sections), CC/skills, CC/agent-sdk/plugins; local smoke test | Document exactly this invocation in `docs/integration/*` (P8). Skill results are read from `.amber/.state/last-run/<skill>.json`, never from `result`. Long runs: export `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`. |
| V9a | Agent SDK options: `plugins` `{"type":"local","path":…}`, `cwd`, `setting_sources`, `permission_mode`, `allowed_tools`, `max_turns`, `model` | holds (Python `ClaudeAgentOptions`). `plugins: list[SdkPluginConfig]`, `type` must be `"local"`, path relative to `cwd` or absolute, no `~` expansion, a nonexistent path is skipped silently. `permission_mode` values: `default`, `acceptEdits`, `plan`, `dontAsk`, `bypassPermissions`, `auto`. `allowed_tools` "does not restrict Claude to only these tools" (use `disallowed_tools`). `model` takes an alias or full name. Also: `env`, `skills`, `system_prompt`. Skills run via prompt `/sdd-amber:<skill> <args>`. | CC/agent-sdk/python#claudeagentoptions, CC/agent-sdk/plugins | Check the init message (`plugins`, `plugin_errors`, `skills`) after start-up; refuse to run if `sdd-amber` is missing. |
| V9b | `setting_sources` must include `"project"` for `CLAUDE.md` | differs: omitted or `None` means all of `user`, `project`, `local` (CLI behaviour); `[]` disables them; an explicit list must include `"project"` for `CLAUDE.md`, rules and project settings. `~/.claude.json`, managed policy and auto memory are read regardless. | CC/agent-sdk/claude-code-features, CC/agent-sdk/python | Pass `setting_sources=["project"]` explicitly (deterministic, keeps user settings of the container out) (P10). |
| V9c | Python package brings the Claude Code engine; Python version | differs on version: PyPI `claude-agent-sdk` 0.2.200 states "The Claude Code CLI is automatically bundled with the package"; wheels are platform-specific (manylinux x86_64/aarch64, macOS arm64, win_amd64, 54–73 MB), `cli_path` overrides it. `requires_python >=3.10` (plugin itself stays 3.9+, section 4.3). The docs page itself does not state the bundling. | https://pypi.org/project/claude-agent-sdk/, CC/agent-sdk/python | Dockerfile: Python 3.10+ base image, no separate Claude Code install; mention that plugin tests under 3.9 are separate from the container (P11). |
| V9d | Environment variables for Claude on Amazon Bedrock | holds: `CLAUDE_CODE_USE_BEDROCK=1`; `AWS_REGION` (order: `AWS_REGION`, `AWS_DEFAULT_REGION`, profile region, `us-east-1`); credentials through the default AWS SDK chain (task/instance role works), or `AWS_BEARER_TOKEN_BEDROCK`; optional `ANTHROPIC_BEDROCK_BASE_URL`, `ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION`, `ANTHROPIC_BEDROCK_REGION_PREFIX`. **Pin models**: unpinned, `opus` → Opus 5.5, `sonnet` → Sonnet 4.5, `haiku` → Haiku 4.5; pin with `ANTHROPIC_DEFAULT_OPUS_MODEL`, `..._SONNET_MODEL`, `..._HAIKU_MODEL` (e.g. `us.anthropic.claude-sonnet-4-6`). IAM: `bedrock:InvokeModel`, `InvokeModelWithResponseStream`, `ListInferenceProfiles`, `GetInferenceProfile`. WebSearch tool unavailable on Bedrock. | CC/amazon-bedrock | AgentCore example sets these in `README.md`/`Dockerfile` (P12). |
| V9e | AgentCore Runtime conventions: `bedrock-agentcore`, `BedrockAgentCoreApp`, `@app.entrypoint`, HTTP port and paths | differs in details: pip package `bedrock-agentcore`; `BedrockAgentCoreApp`, `@app.entrypoint`, `app.run()` confirmed; host `0.0.0.0`, port **8080** (configurable via `protocolConfiguration.port`), `POST /invocations`, `GET /ping`, optional `/ws`; **container must be ARM64 by default** (x86_64 on platform version V2); payload up to 100 MB; JSON or SSE responses. The docs now lead with an `agentcore` CLI (`create`, `dev`, `build`, `deploy`, `invoke`); the starter toolkit is secondary. An `InvokeAgentRuntimeCommand` operation exists for deterministic commands in the same session. | AWS/runtime-http-protocol-contract.html, AWS/runtime-get-started-cli.html, AWS/runtime-invoke-agent.html | Dockerfile built for `linux/arm64` (or platform V2 with x86_64 declared); entrypoint validates `prompt` is a string (AWS security note) (P11). |
| V9f | Session IDs and the boto3 invocation | holds: client `boto3.client("bedrock-agentcore")`, operation `invoke_agent_runtime(agentRuntimeArn=…, runtimeSessionId=…, payload=bytes, [qualifier, contentType, accept])`, response body in `response["response"]` (stream; check `contentType` for `text/event-stream` vs `application/json`). `runtimeSessionId`: header `X-Amzn-Bedrock-AgentCore-Runtime-Session-Id`, **length 33–256** (a UUID is 36), same ID continues the same microVM session. OAuth-configured runtimes cannot use the AWS SDK. | AWS/API_InvokeAgentRuntime.html (APIReference), AWS/runtime-invoke-agent.html | `client.py` generates IDs of at least 33 characters; use SigV4/IAM auth (P11). |
| V9g | Maximum request / session duration; how long work is reported busy | holds with numbers: synchronous request timeout 15 minutes (not adjustable); max session lifetime 8 hours; idle timeout default 15 minutes (900 s, configurable 60–28800 s via lifecycle settings); a session reporting `HealthyBusy` is not idle-terminated until max lifetime. Report busy by `app.add_async_task("name")` → `task_id` and `app.complete_async_task(task_id)` (SDK keeps `/ping` status), or a custom `@app.ping` handler returning `PingStatus.HEALTHY_BUSY`. The entrypoint must not block `/ping` (run work in a thread/async), do not advance `time_of_last_update` on every ping. [Duration figures come from the AWS quota page via a search summary; the page fetch itself was truncated, re-check before relying on numbers.] | AWS/runtime-long-run.html, AWS/runtime-http-protocol-contract.html, AWS/bedrock-agentcore-limits.html, AWS/runtime-lifecycle-settings.html | 11.1 design (background SDK run + `add_async_task`) fits. Document the 8-hour ceiling: a run longer than that must be resumable (`resume` actions) (P11). |

**Counts:** 30 rows. holds 24, differs 4 (V6, V9b, V9c, V9e), not documented 2 (V4, V7).

### Deviations

Each difference, with the fallback to apply. Proposed decision records are in `.state-build/B01-deviations.md` (P-numbers).

1. **V6 transcripts (row V6):** the encoding is documented, the entry format is explicitly internal and unstable. Fallback: section 8.4 defensive rules; take the transcript path from the hook input `transcript_path` when available, otherwise look the session ID up in every directory under `~/.claude/projects/`, applying the documented encoding only as a hint (P13).
2. **V9b `setting_sources`:** default is all three sources, not none. Fallback: set `setting_sources=["project"]` explicitly in the AgentCore example (P10).
3. **V9c Python version:** the SDK needs Python 3.10+, the plugin 3.9+. Fallback: the container image uses 3.10+ (P11).
4. **V9e AgentCore platform:** ARM64 container by default; CLI-first workflow; documented port/paths as in 11.1. Fallback: Dockerfile for `linux/arm64`, README uses the `agentcore` CLI and notes the starter toolkit as alternative (P11).
5. **V4 `bin/` in subagents and on Windows is undocumented:** fallback is the absolute `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber"` form in all agent prompts; skills use the bare command (P3).
6. **V7 minimum version has no single documented value:** declare the tested version 2.1.353 as the minimum in `engines` (P4; decision D00045).
7. **Nuances that change behaviour although the fact holds:** `allowed-tools` clears after the invoking turn (P9); `--bare` disables plugin hooks, so headless runs must not use it, and `-p` waits at most 10 minutes for background subagents (P8); agent type is plugin-namespaced and also set for `--agent` main threads (P1); hook output over 10,000 characters is replaced by a file path (P6); shell-form hooks only, because exec form needs a real executable (P14); plugins with `bin/` cannot be installed on claude.ai/Cowork (P15); a marketplace `description` is needed for `--strict` (P5).
