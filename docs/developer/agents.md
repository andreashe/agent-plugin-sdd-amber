# Agents

The plugin ships eight subagents in `agents/`. Each does one job in a fresh context. Skills and the run engines start them; users do not call them directly. Addressed as `sdd-amber:<name>`.

## Common rules

- **Frontmatter:** `name`, `description`, `tools`, `model: inherit`, `maxTurns` (extractor 40, others 150). No other fields; plugin agents ignore `hooks`, `mcpServers` and `permissionMode`.
- **Length:** each prompt is under 150 lines. Long checklists live next to the skill that uses them (`skills/review/checklist.md`, `skills/architect/rubric.md`, `skills/rebuild/phases/*.md`).
- **The rulebook is not repeated.** It reaches the agent through the project's `CLAUDE.md` import. The prompt adds only what is specific.
- **Agents cannot ask the user.** `AskUserQuestion` is not available in subagents. An open point goes to the inbox (or into the agent's result) and is reported.
- **No git writes.** Stated in every prompt; the guard denies git writes for plugin agents.
- **Launcher path.** Agent prompts call `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber"` (D00044), because a bare `bin/` command in subagents is undocumented.
- **Result format.** At most 15 lines, never file contents:

```
RESULT: ok | partial | blocked
Files written: <paths>
Counts: <e.g. 14 findings (9 intended, 3 unclear, 2 suspicious)>
Open points: <one line each, or "none">
```

## Where an agent may write

The `tools` list cannot restrict paths. **The guard hook enforces the write area (policy C)**; see [hooks.md](hooks.md). "Read-only" agents have `Write` only so they can leave a report.

| Agent | `tools` | May write (guard) |
|---|---|---|
| `amber-extractor` | Read, Grep, Glob, Write | `.amber/inbox/**` |
| `amber-reviewer` | Read, Grep, Glob, Write, Bash | `.amber/inbox/**` |
| `amber-judge` | Read, Write | `.amber/layers/tech/comparisons/A*/scores-*.json` |
| `amber-verifier` | Read, Grep, Glob, Write, Bash | `.amber/inbox/**`, `.amber/rebuild-verdicts.json` |
| `amber-resolver` | Read, Grep, Glob, Write, Edit, Bash | `.amber/**` except script-owned files |
| `amber-architect` | Read, Grep, Glob, Write, Edit, Bash, WebSearch, WebFetch | `.amber/**` except script-owned files |
| `amber-test-writer` | Read, Grep, Glob, Write, Edit, Bash | unlocked files under `testPaths`; `.amber/inbox/**` |
| `amber-implementer` | Read, Grep, Glob, Write, Edit, Bash | the project and `.amber/inbox/**`; not tests, locked files; protected paths only in the skeleton step of a rebuild |

An agent with `Bash` can technically change files through shell commands. The prompt forbids it, the guard blocks the detectable cases, and the run gates (fingerprints, protected hashes) catch the rest.

## The agents

| Agent | Job | Started by | Input | Output |
|---|---|---|---|---|
| `amber-extractor` | analyse one chunk of an existing project (code, tests, config, user messages) | `extract` | chunk ID and file list from `inbox/extract-plan.md` | one inbox file `extract-<chunk-id>.md` with finding blocks (kind `finding`) |
| `amber-resolver` | decide inbox items and apply them, with a question only for what nobody but the user can know (mode *ask*), apply answers to specs, rationale, decisions, audit events (mode *apply*) | `resolve` | area, answered question IDs, settings `confirmFeatures`, `requireReasons`; work files in `.amber/.state/work/` | `questions.md` (`Q?` numbered by the CLI), spec and decision edits, audit events via the CLI |
| `amber-architect` | mode *comparison*: brief and variants; mode *rebuild*: elaborate the winning variant into `layers/tech` | `architect`, rebuild steps `1 variants`, `1 architecture` | topic, areas, rules; or a phase instruction file | `brief.md`, `variant-*.json`; or `layers/tech` rules and decisions, `amber.json` settings |
| `amber-judge` | score variants with the rubric in the order given; never picks a winner | `architect`, rebuild `1 judge-n` | `rubric.md`, `brief.md`, variants, `metrics.json` | `scores-<n>.json` with evidence naming real components |
| `amber-test-writer` | outside-in tests tagged with rule IDs, red against the missing code | implement `red`, rebuild `2 red` | area, rules (`{id, text}`), test paths | test files |
| `amber-implementer` | code for skeleton, green, refactor, repair, docs modes; never touches tests | implement `green`, `docs`; rebuild `skeleton`, `3 green`, `4 refactor`, `5 repair`, `7 docs` | the step's instruction file and the failure text of the last attempt | project files; `inbox/rebuild-test-doubt-<area>.md` or `inbox/implement-assumption-<date>.md` when needed |
| `amber-verifier` | check what scripts cannot: review rules, kept layers, fixed requirements | rebuild `5 verify` | list of items to judge | `.amber/rebuild-verdicts.json` (`pass`, `fail`, `unverified`, one-line reason, evidence) |
| `amber-reviewer` | review code and blueprint against `skills/review/checklist.md` in a fresh context | `review`, rebuild `6 review` | area or scope | inbox report of finding blocks; in `implement` and `rebuild` a JSON findings file |

The judge reports open points in its result block only, because policy C lets it write nothing else; the architect skill records them with `inbox add` (B07 fix).

## Model selection

Models are never written into agent or skill files. One mechanism for all:

```
amber.json -> models {extract, resolve, review, architect, judge, tests, implement}   (daily skills)
rebuild.md -> ## Models {architect, judge, tests, implement, verify, review}           (rebuild)
        |
        v
sdd-amber preflight --json         (skills)        sdd-amber rebuild next --json / implement next --json   (runs)
        |                                                       |
        +--------> skill passes the alias as the Agent tool's `model` parameter <---+
```

- Allowed values: `haiku`, `sonnet`, `opus`, `fable`, `inherit`. `validate` rejects anything else.
- `inherit` means: pass no `model` parameter; the agent uses the session's model.
- The Agent tool's `model` parameter beats the agent's frontmatter, which beats `CLAUDE_CODE_SUBAGENT_MODEL`. An organization's `availableModels` or `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` override everything.
- The third judge pass uses the `architect` model.
- `tests/test_plugin_files.py` checks that no model name appears in any skill or agent file.

## Writing or changing an agent

1. Keep one responsibility. Under 150 lines.
2. State: what it may read, what it may write (same as policy C), where output goes, the litmus test (spec says what and why, never how), "never run a git write", "you cannot ask the user", and the result block.
3. Add the agent to `AGENT_AREAS` and `_agent_allows` in `hooks/guard/policies.py` and to the table in [hooks.md](hooks.md). An `amber-*` agent not known to the guard may not write at all.
4. Add a case to `tests/test_guard.py`, and run `python tests/run.py plugin_files`.
5. Pass the model alias from the skill, never hard-code one.
