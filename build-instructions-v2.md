# Build Instructions v2: `sdd-amber` — a Claude Code Plugin for Spec-Driven Development

> **How to use this file:** Open Claude Code in the plugin repository (it may already contain `LICENSE`, `.gitignore` and this file) and say:
> *"Read `build-instructions-v2.md` completely and build the plugin exactly as described. Follow the bootstrap procedure in section 2."*
>
> Everything in this document is a requirement unless it is explicitly marked as a suggestion.
> This is revision 2 of the specification. Section 13 ("Revision notes") lists every change against revision 1 and the reason for it. Section 13 is information for the human reader; it contains no additional requirements.

---

## 0. Before you start (instructions for Claude Code)

1. **Read this whole document before writing anything.** It is long on purpose. Many sections depend on each other.
2. **Re-verify the Claude Code mechanics** listed in section 0.2 against the official documentation (https://code.claude.com/docs, reachable from https://docs.claude.com) before creating files. Section 0.1 records what was verified when this document was written. If anything in this document conflicts with the current documentation, **follow the documentation**, change as little as possible, and record the deviation as a decision record (see section 2).
3. **All files, code, comments, documentation and messages of the plugin must be in English.**
4. **Ask before guessing.** If something in this document is ambiguous and the choice is expensive to undo, ask me. For small choices, decide, and record it as a decision record.
5. **Never perform git write operations** while building (no `git add`, `commit`, `push`, `tag`, `stash`, `checkout`, `reset`, …). I review and commit myself.

### 0.1 Platform facts this document relies on (verified 2026-12-21)

These facts were checked against the official documentation on the date above. They are the technical basis of the design. Do not re-derive them; only re-verify them.

**Plugins**
- The manifest is `.claude-plugin/plugin.json`. Only `name` is required. All components (`skills/`, `agents/`, `hooks/`, `bin/`) live at the plugin root, not inside `.claude-plugin/`.
- `version` in the manifest pins the installed version: users only receive an update when `version` changes.
- `${CLAUDE_PLUGIN_ROOT}` is the absolute path of the installed plugin version. It changes on every update, so nothing may be written there. It is substituted in hook commands, in skill and agent Markdown bodies, and in `allowed-tools` Bash rules of plugin skills. It is exported as an environment variable to hook processes only, not to the Bash tool.
- Executables in the plugin's `bin/` directory are on the Bash tool's `PATH` while the plugin is enabled and can be run as bare commands. They come after the user's own `PATH`.
- Marketplace-installed plugins are copied into a cache; a plugin cannot reference files outside its own directory.
- Local testing: `claude --plugin-dir <plugin-directory>`. Validation: `claude plugin validate <path> [--strict]`. In-session reload: `/reload-plugins`.
- Install scopes: `user` (all projects), `project` (committed `.claude/settings.json`), `local`.
- A `CLAUDE.md` at the plugin root is not loaded.

**Skills**
- Layout `skills/<skill-name>/SKILL.md`. Plugin skills are invoked as `/sdd-amber:<skill-name>`.
- Frontmatter fields used by this plugin: `name`, `description`, `when_to_use`, `argument-hint`, `disable-model-invocation`, `allowed-tools`. All frontmatter fields are optional; `description` + `when_to_use` are truncated at 1,536 characters in the skill listing.
- `disable-model-invocation: true`: only the user can start the skill, and its description is not loaded into context.
- `allowed-tools` grants permission without prompting while the skill is active; it does not restrict other tools. Syntax example: `Bash(sdd-amber *)`.
- Recommended maximum size of `SKILL.md`: 500 lines. Long material belongs in supporting files next to it.
- **After auto-compaction only the first 5,000 tokens of each invoked skill are re-attached** (25,000 tokens combined for all skills). A long-running skill must therefore keep its critical instructions at the top and its state on disk.
- A skill with `context: fork` runs in a subagent. This plugin does not use `context: fork`, because subagents cannot ask the user questions.

**Subagents**
- Layout `agents/<agent-name>.md`, required frontmatter `name` and `description`. Plugin agents are addressed as `sdd-amber:<agent-name>`.
- For plugin agents the frontmatter fields `hooks`, `mcpServers`, `permissionMode` and `initialPrompt` are **ignored**. Supported and used here: `name`, `description`, `tools`, `model`, `maxTurns`.
- `tools` lists tool names. **Bash cannot be restricted by pattern and file writes cannot be restricted by path in agent frontmatter.** Path restrictions must be enforced by a `PreToolUse` hook.
- **The model can be chosen per invocation:** the `model` parameter of the Agent tool call (alias only: `sonnet`, `opus`, `haiku`, `fable`) has the highest priority, then the agent's `model` frontmatter (including `inherit`), then the environment variable `CLAUDE_CODE_SUBAGENT_MODEL`, then the model of the calling conversation. `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` and a managed `availableModels` list can override this.
- Subagents get their Markdown body as system prompt, load the project `CLAUDE.md`, and do **not** see the parent conversation. `AskUserQuestion` is removed from every subagent.
- Subagents started from the main conversation run in the background by default; several can run in parallel. Their permission prompts appear in the main session.
- Plugin hooks also fire for tool calls made inside subagents. The hook input then contains `agent_id` and `agent_type`.

**Hooks**
- Plugin hooks are defined in `hooks/hooks.json` with a top-level `"hooks"` key (a file without that wrapper fails to load).
- Events used by this plugin: `SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`. `Stop` does not fire for subagents and has no matcher.
- Matchers are exact names or `|`-separated lists (`Write|Edit`); other characters turn the matcher into an unanchored regular expression.
- Hook input (JSON on stdin) contains at least `session_id`, `cwd`, `hook_event_name`; `PreToolUse`/`PostToolUse` add `tool_name` and `tool_input` (`file_path` for `Write`/`Edit`/`Read`, `command` for `Bash`); `Stop` adds `stop_hook_active` and `last_assistant_message`. File paths are absolute and use backslashes on Windows.
- Exit code 0: success, stdout is parsed as one JSON object. Exit code 2: blocking error, stderr is the reason. Any other exit code: non-blocking error.
- Blocking and feedback: `PreToolUse` → `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "…"}}`; `PostToolUse` and `Stop` → `{"decision": "block", "reason": "…"}`; `SessionStart` → plain text on stdout is added to the context.
- Context added by a hook is limited to 10,000 characters.
- `stop_hook_active` is `true` when Claude is already continuing because of a Stop hook. Claude Code additionally ends the turn after 8 consecutive Stop-hook blocks.
- Default timeout of command hooks is 600 seconds; `timeout` (seconds) can be set per hook. A timed-out hook is cancelled and does not block.
- Hook commands run in the session's current directory, which is not guaranteed to be the project root. `CLAUDE_PROJECT_DIR` and `CLAUDE_PLUGIN_ROOT` are available as environment variables.
- On Windows, command hooks run in Git Bash if it is installed, otherwise in PowerShell.

**Settings, memory, permissions**
- Session transcripts are stored as `~/.claude/projects/<encoded-project-path>/<session-id>.jsonl` (`CLAUDE_CONFIG_DIR` replaces `~/.claude`). `cleanupPeriodDays` (default 30, minimum 1) controls when they are deleted. The path encoding and the JSONL record format are not documented.
- `CLAUDE.md` should stay under 200 lines. `@path` inside `CLAUDE.md` imports another file. The project-root `CLAUDE.md` (with its imports) is re-injected after compaction. HTML block comments in `CLAUDE.md` are stripped before injection.
- Claude Code reads `AGENTS.md` natively only when no `CLAUDE.md` exists (default setting). The recommended bridge is a `CLAUDE.md` containing `@AGENTS.md`.
- Permission rules have the form `Tool(specifier)`, for example `Bash(sdd-amber *)`. "Yes, and don't ask again" stores such a rule in `.claude/settings.local.json`.

### 0.2 Must be re-verified at build time

Check each item, and record the result in `docs/developer/architecture.md` (section "Verified platform facts"). Where the reality differs, apply the stated fallback.

| # | Item to verify | Fallback if it does not hold |
|---|---|---|
| V1 | Everything in section 0.1 still holds. | Follow the documentation, record a decision. |
| V2 | The exact value of `agent_type` in hook input for plugin agents (`amber-extractor` or `sdd-amber:amber-extractor`). | None needed: the hook code must accept both forms (match on the part after the last `:`). |
| V3 | The limits of the interactive question tool (`AskUserQuestion`). Expected: 1–4 questions per call, 2–4 options per question, optional multi-select, an automatic free-text "Other" answer. | Use the batching rules of section 5.0 with the real limits. |
| V4 | A bare command from the plugin's `bin/` directory is found by the Bash tool in the main conversation and inside subagents, on every supported platform. | Use the absolute form `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber"` in skills and agent prompts. |
| V5 | The schema of `.claude-plugin/marketplace.json` for a marketplace that contains the plugin in the same repository. | Document `--plugin-dir` as the only local installation method. |
| V6 | The record format of session transcripts (`*.jsonl`) and the directory-name encoding. | See the defensive rules in section 8.4 (`history-extract`). |
| V9 | For the reference integration (section 11.1): the Claude Agent SDK option names used there (`plugins` with `{"type": "local", "path": …}`, `cwd`, `setting_sources`, `permission_mode`, `allowed_tools`, `max_turns`, `model`); whether the Python package brings the Claude Code engine itself or needs it installed; that `setting_sources` must include `"project"` for the project's `CLAUDE.md` (and with it the rulebook import) to load; the environment variables for using Claude through Amazon Bedrock; the current AgentCore Runtime conventions (`bedrock-agentcore` package, `BedrockAgentCoreApp`, `@app.entrypoint`, the HTTP port and paths, session IDs, the maximum duration of a request and of a session, and how long-running work is reported as busy); the boto3 client and operation for invoking a runtime. | Follow the current documentation; record every difference in `docs/integration/agentcore/README.md` under "Verified on <date>". |
| V8 | Skills can be started headless with `claude -p "/sdd-amber:<skill> <args>"`, and the run ends with the skill's summary as output; `--output-format json` returns a parseable result. | Document the exact headless invocation that works; if skills cannot be invoked headless, external systems use the CLI for all deterministic actions and start skills only interactively. |
| V7 | The minimum Claude Code version that provides everything in section 0.1. | State it in `README.md` and `docs/user/configuration.md`; add `engines` to the manifest only if the documentation still supports that field. |

### 0.3 Supported platforms

- macOS, Linux and WSL: fully supported.
- Native Windows **with Git for Windows (Git Bash)**: fully supported. This is a first-class target; test on it.
- Native Windows without Git Bash: not supported. The hooks must do nothing there (they must never break a session), and `docs/user/troubleshooting.md` must explain the requirement.
- Runtime requirement: **Python 3.9 or newer**, standard library only (see section 4.3).

---

## 1. Purpose and core idea

### 1.1 The problem

When software is developed with AI models, the source code is only the *how*. The *what* and the *why* — which problem is solved, which rules apply, which choices were deliberate and which were accidents or shortcuts — gets lost. Later, a stronger model asked to rebuild the software from the old code will treat every flaw of the weaker model as intent.

### 1.2 The solution

`sdd-amber` continuously records the *what* and the *why* in a project folder named **`.amber/`** (the "blueprint"), separate from the code, in plain language. It keeps that record up to date during normal development, and it can later drive a **full rebuild** of the software by a different (usually stronger) model, using the blueprint and behavior tests — not the old code — as the source of truth.

The name: amber preserves things unchanged through time, as the blueprint preserves the knowledge of a project.

### 1.3 Guiding principles (apply to everything)

1. **Separate the *what* from the *how*.** The blueprint describes observable behavior, rules, contracts and intent. Never implementation details.
2. **The litmus test** for anything written into a `spec.md`:
   > *"Would this sentence still be true if someone rewrote the code from scratch, even in another programming language?"*
   > If yes, it belongs in the spec. If no, it is implementation and must not be there.
   - ✅ "A child pays 30 EUR per year." ❌ "`calculateFee()` uses a dictionary lookup."
3. **Behavior tests from the outside.** Tests check inputs and outputs, not internals. A rebuild may throw away all code; as long as the behavior tests pass, the behavior is preserved.
4. **Every rule has an ID and (ideally) a test.** The test references the rule ID.
5. **Distinguish mandates from suggestions.** Things the user explicitly demanded ("this command must run exactly like this") are **fixed requirements** and must be marked as such. Everything the AI invented on its own may be improved in a rebuild.
6. **Clear precedence, so outdated information never wins:**
   `spec.md` (current truth) > `decisions/` (history and reasons) > everything else.
   `CHANGELOG.md`, `docs/` and the source code are **outputs, never sources** of the blueprint.
7. **Scripts where nothing may go wrong, models where judgment is needed.** Deterministic checks (status, progress lists, fingerprints, diffs, phase gates, index files, ID allocation) are scripts, not model instructions.
8. **Token economy.** Never load the whole blueprint. Read the table of contents, pick the relevant area, read only that. Use cheaper models for bulk work; use expensive models only where deep reasoning pays off (architecture).
9. **The plugin never runs `git commit`, `git push` or any other git write operation.** Committing is always left to the user. Read-only git commands (`git status`, `git diff`, `git log`, `git ls-files`) are allowed. "Git write operation" means every git command that changes the repository, the index, the working tree, the configuration or a remote, and every command that contacts a remote (`clone`, `fetch`, `pull`).
10. **The human stays in the loop for meaning.** Everything uncertain goes to the inbox as a question, never silently into the spec.

### 1.4 Terms

| Term | Meaning |
|---|---|
| Blueprint | The `.amber/` folder of a project. |
| Blueprint root | The directory that contains `.amber/amber.json`. Found by walking up from the current directory (section 3.0). |
| Project root | The directory that contains `.amber/`. All relative paths in `amber.json` are relative to it. |
| Area | A domain topic under `.amber/behavior/`. Always carried over in a rebuild. |
| Layer | A topic under `.amber/layers/`. Kept or set free per rebuild. |
| Rule | One row in the rule table of a `spec.md`, with a permanent ID. |
| Fixed requirement | A rule the user demanded literally; a rebuild must keep it exactly. |
| Decision record | One file `D<nnnnn>-<title>.md` describing a choice and its reason. |
| Inbox | `.amber/inbox/`: everything not yet decided. |
| CLI | The plugin's single command-line program `sdd-amber` (section 8). |

---

## 2. Bootstrap procedure (chicken-and-egg)

The plugin does not exist yet, so it cannot record its own blueprint. Do this:

1. **Step 1 — Write the plugin's own `.amber/` by hand** from this document, following the exact structure and formats in section 3.
   - Every decision in this document becomes a numbered decision record. Use the seed list in **Appendix A** for the first records, with exactly those IDs and titles, so the numbering is reproducible. Further decisions made while building continue the numbering.
   - Every skill gets its own area under `behavior/` (`init`, `presets`, `extract`, `resolve`, `status`, `review`, `release`, `migrate`, `rebuild-config`, `rebuild`, `architect`, `implement`), plus one area `hooks`. This exceeds the "3–8 areas" rule of thumb of section 3.2 on purpose, because each skill is a cohesive topic.
   - The cross-cutting areas of the plugin's own blueprint contain: `data/` = the blueprint file formats (section 3) and the format version; `api/` = the CLI contract (commands, flags, exit codes, `--json` output) and the hook input/output contract; `integrations/` = the Claude Code mechanics the plugin uses (section 0.1), read-only git, Python.
   - `layers/tech` records the script language, the single-CLI design and the supported platforms. `layers/docs` and `layers/linting` are filled from the two built-in presets.
2. **Step 2 — Build the plugin from that blueprint.** This is the first real test of the concept. Follow the feature workflow of section 6.2: rules `planned`, tests red, code green, rules `implemented`.
3. **Step 3 — Dogfooding.** Once the plugin works, load it for its own repository (`claude --plugin-dir .`) and let it maintain its own blueprint from then on. `sdd-amber validate` and `sdd-amber status` must run cleanly on the plugin's own blueprint.

Show me the blueprint from step 1 for review before starting step 2.

---

## 3. The `.amber/` folder (the blueprint) — structure in a user project

```
my-project/
│
├── CLAUDE.md                     ← ONE short reference block pointing to .amber/README.md
├── AGENTS.md                     ← the same reference block (for other AI tools)
├── CHANGELOG.md                  ← output of the `release` skill, never a source
├── README.md                     ← project readme (short, see docs preset)
├── docs/                         ← output, never a source
├── src/
├── tests/
│
└── .amber/
    │
    ├── README.md                 ← ALL rules for working with the blueprint (≤ 150 lines)
    ├── amber.json                ← format version + settings (machine-readable)
    ├── status.json               ← generated project status for other software (section 8.6); never committed
    ├── progress.json             ← generated progress of the current or last implement/rebuild run (section 8.6.1); never committed
    ├── .gitignore                ← exactly four entries: .state/, status.json, progress.json and inbox/status.json
    ├── .state/                   ← local runtime state of hooks and scripts; never committed
    │
    ├── rebuild.md                ← only created by `rebuild-config`
    ├── rebuild-state.json        ← only during a rebuild (target project)
    ├── rebuild-progress.md       ← only during a rebuild (target project), script-generated
    ├── rebuild-verdicts.json     ← only during a rebuild (target project), written by the verifier
    ├── .lock-tests               ← test protection list (section 6.5); during a rebuild or manual
    │
    ├── audit/                    ← traceability: one immutable file per event (section 3.14)
    │   ├── index.json            ← generated, machine-readable
    │   ├── index.md              ← generated, human-readable
    │   ├── E00001-baseline-from-extract.md
    │   ├── E00002-feature-family-discount.md
    │   └── E00003-architecture-storage.md
    │
    ├── inbox/                    ← everything not yet decided
    │   ├── requests.md           ← the user's standard file for new wishes (template; reset after processing)
    │   ├── questions.md          ← open questions for the human (generated by `resolve`)
    │   ├── status.json           ← machine-readable inbox state (generated, section 3.8.1); never committed
    │   ├── *.md                  ← notes, findings, reports
    │   └── archive/<date>/       ← processed items; never read again by skills
    │
    ├── behavior/                 ← ALWAYS carried over in a rebuild
    │   ├── overview.md           ← what, for whom, why + list of all areas
    │   │
    │   ├── <area>/               ← one folder per domain area (e.g. members, fees)
    │   │   ├── spec.md
    │   │   ├── decisions/
    │   │   │   ├── index.md      ← generated: ID | Title | Status | Version
    │   │   │   ├── D00001-monthly-billing.md
    │   │   │   └── D00003-half-fee-from-july.md
    │   │   ├── examples/         ← optional: golden files (section 3.5)
    │   │   └── attachments/      ← optional: literal material for fixed requirements
    │   │
    │   ├── data/                 ← domain model + data that must survive
    │   │   ├── spec.md
    │   │   └── decisions/
    │   ├── api/                  ← interfaces the software OFFERS
    │   │   ├── spec.md           ← consumers, auth, rate limits, versioning
    │   │   ├── openapi.yaml      ← (if REST) the exact contract; openapi.json is equally valid
    │   │   ├── examples/
    │   │   └── decisions/
    │   └── integrations/         ← external things the software USES
    │       ├── spec.md           ← external commands, services, files, env vars
    │       └── decisions/
    │
    └── layers/                   ← always recorded, CHOSEN per rebuild
        ├── design/               ← colors, fonts, spacing, components
        │   ├── spec.md
        │   ├── screenshots/
        │   └── decisions/
        ├── tech/                 ← language, framework, database, architecture (classic ADRs)
        │   ├── spec.md
        │   ├── decisions/
        │   └── comparisons/      ← architecture comparisons A<nnnnn> (section 6.2.2)
        ├── copy/                 ← tone, wording, form of address, error messages, labels
        │   ├── spec.md
        │   └── decisions/
        ├── operations/           ← hosting, Docker, deployment, environments
        │   ├── spec.md
        │   └── decisions/
        ├── docs/                 ← RULES for how documentation is structured
        │   ├── spec.md
        │   └── decisions/
        └── linting/              ← linter, formatter, static analysis rules
            ├── spec.md
            └── decisions/
```

### 3.0 Finding the blueprint

- **One rule for skills, CLI and hooks:** the blueprint root is the nearest directory, starting at the current directory and walking up to the filesystem root, that contains `.amber/amber.json`. Hooks start at the `cwd` field of the hook input and fall back to `CLAUDE_PROJECT_DIR`.
- A repository may contain several blueprints in different subdirectories (monorepo, or the example project inside the plugin repository). One session works with exactly one blueprint: the nearest one.
- The plugin never creates `.amber/` implicitly. Only `init` (and `rebuild-config`, for a rebuild target) create it.

### 3.1 Naming rules

- Every area and every layer folder contains **exactly the same standard files**: `spec.md` and a `decisions/` folder with `index.md`. The folder name says what it is about. No double naming like `tech/tech.md`.
- Areas are named after **domain concepts a non-developer would use** (members, fees, events), **not** after code folders. Ideally the code mirrors the area names (`src/fees` ↔ `.amber/behavior/fees`), so the hooks and humans can map one to the other.
- The plugin must work with any area names; `members/fees/events` are only examples.
- **Area and layer IDs** are the folder names. They match `[a-z][a-z0-9]*(-[a-z0-9]+)*`, are at most 30 characters long, and are unique across areas *and* layers (an area must not be called `tech`), because rule IDs are derived from them.
- Renaming an area or layer is not supported, because rule IDs would change. To restructure, create the new area, move rules by removing them in the old area and adding new rules in the new one, with a decision record.

### 3.2 How areas are chosen (used by `init`, `extract` and normal development)

- An area is a cohesive domain topic with its own rules and vocabulary (a "bounded context" in Domain-Driven Design terms).
- Start small: 3–8 areas for a typical project. Split an area only when its `spec.md` gets too big (rule of thumb: more than about 300 lines; `status` warns above 300) or when it clearly contains two vocabularies.
- `data/`, `api/` and `integrations/` are **cross-cutting standard areas** and exist in every blueprint. If one does not apply, its `Purpose` section says "Not applicable." and its rule table is empty.
- Every area must be listed with a one-line description and keywords in `behavior/overview.md`, so Claude can route a request ("add a family discount") to the right area without being told file names.

**`behavior/overview.md` format:**

```markdown
# <Project name>

## What and why
Two to five sentences: what the software does, for whom, and which problem it solves.

## Areas
| Area         | Description                                   | Keywords                         |
|--------------|-----------------------------------------------|----------------------------------|
| members      | Who is a member and how membership changes.   | join, leave, family, address     |
| fees         | What members pay and when.                    | fee, discount, billing, invoice  |
| data         | Domain model and data that must survive.      | entity, database, migration      |
| api          | Interfaces the software offers.               | REST, CLI, export, file format   |
| integrations | External things the software uses.            | bank, mail, env var, command     |

## Cross-cutting behavior
Optional: roles and permissions, non-functional requirements that span areas.
```

`validate` reports an error if an area folder is missing from the table or the table lists a non-existing area.

### 3.3 `spec.md` format (areas and layers)

```markdown
# <Area name>

<!-- amber:area id=fees -->

## Purpose
One or two sentences: what this area is for and whose problem it solves.

## Rules
| ID      | Rule                                                        | Status      | Since      | Verify | Decision |
|---------|-------------------------------------------------------------|-------------|------------|--------|----------|
| fees-1  | A child pays 30 EUR per year.                               | implemented | 1.0.0      | test   | —        |
| fees-2  | An adult pays 60 EUR per year.                              | implemented | 1.0.0      | test   | —        |
| fees-3  | Members joining from July onwards pay half the yearly fee.  | implemented | 1.2.0      | test   | D00003    |
| fees-4  | ~~Fees are billed pro rata per month.~~                     | removed     | 1.0.0      | test   | D00001, D00003 |
| fees-7  | Families with 3+ members get 20% off the total.             | planned     | —          | test   | D00009    |
| fees-8  | Fee calculation for 10,000 members finishes within 2 s.     | implemented | unreleased | review | —        |

Rules are written as concrete, testable examples where possible
("Given … when … then …" is allowed for complex rules).

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID      | Requirement                                                              | Status      | Since | Verify | Source                              |
|---------|--------------------------------------------------------------------------|-------------|-------|--------|-------------------------------------|
| fees-F1 | The bank export uses format XYZ exactly as in `attachments/bank-xyz.pdf`. | implemented | 1.1.0 | test   | user instruction, session 2026-03-10 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules           | Reason                                                                                           | Basis   | Origin |
|-----------------|--------------------------------------------------------------------------------------------------|---------|--------|
| fees-3          | Members who join late in the year should not pay for months they cannot use; this keeps sign-ups in the second half of the year attractive. | stated  | E00001  |
| fees-7, fees-8  | The club wants to keep large families as members; families had left because of the total cost.  | stated  | E00002  |
| fees-F1         | The house bank accepts only format XYZ for direct debits.                                         | stated  | E00001  |
| fees-1, fees-2  | —                                                                                                | not stated | E00001 |

## Out of scope
What this area deliberately does NOT do.

## Open points
Links to inbox items, if any.
```

Layer specs carry `<!-- amber:layer id=tech -->` instead of the area marker.

**Rationale (the "why")**
- Every rule and fixed requirement should be covered by a `Rationale` entry that states the business reason: which goal, business case, customer need, legal or contractual obligation, or external constraint makes the rule necessary. The rules say *what*; the rationale says *why*. The rationale is part of `spec.md`, so it is carried into every rebuild and read by everyone who reads the rules.
- **Basis:** `stated` — the user gave the reason (in a request, an answer, or a note); `derived` — the resolver or extractor concluded it from the blueprint or the evidence (for example a code comment or the area's purpose), and it is marked as such so nobody mistakes it for the user's statement; `not stated` — no reason is known. `not stated` is allowed; it is never filled in by guessing.
- **Origin:** the audit event (`E<nnnnn>`) or decision record (`D<nnnnn>`) the reason comes from.
- The reason is written in new words, like the requirements (section 3.14.1, rule 3), and states the substance completely: figures, deadlines, names of contracts or laws stay exact.
- A business reason that explains a *choice between alternatives* also goes into the decision record's `Context`; the `Rationale` entry then references the decision. The two do not compete: the decision explains why this option and not another, the rationale explains why the rule exists at all.
- When a reason changes, the entry is edited in place and the change is recorded in the audit (`feature-change`) or a decision record; the reason of a removed rule stays in the table, struck through, together with the rule.
- How the rationale is used: the architect weighs alternatives with it (a performance rule that exists because of a contract weighs more than one that exists for convenience); the test writer knows which edge cases matter; `review` checks that code and rules still serve the stated reason; a rebuild never drops a rule whose reason is `stated` without a decision of the user.
- `status` reports per area the number of rules without a rationale entry and with `not stated`; `validate` warns when a non-removed rule has no entry at all.

**Rule IDs**
- `<area>-<n>` for rules, `<area>-F<n>` for fixed requirements; for layers `<layer>-<n>` and `<layer>-F<n>`. `<n>` is a positive integer without leading zeros.
- IDs are never reused and never renumbered. The next number is the highest number ever used in that table plus one (removed rules stay in the table, so the highest number is always visible).

**Columns**
- **Status:**
  - `planned` — decided, not yet built.
  - `implemented` — built; for `Verify: test` only allowed when its tagged test is green (section 6.2).
  - `shortcut` — implemented, but known to be a workaround. Requires a decision record with status `shortcut` in the `Decision` column.
  - `removed` — no longer valid. The row stays in the table, the rule text is struck through (`~~text~~`), and the removing decision is appended to the `Decision` column.
- **Since:** `—` while `planned`; `unreleased` once implemented; replaced by the version number by the `release` skill.
- **Verify:** how the rule is checked.
  - `test` (default) — by behavior tests tagged with the rule ID.
  - `review` — the rule cannot be tested from the outside with reasonable effort (look and feel, wording, some non-functional rules). It is checked by a reviewer; in a rebuild by the `amber-verifier` agent. Use sparingly; `status` reports the number of `review` rules per area.
- **Decision:** `—`, or one or more decision IDs separated by commas.
- **Source** (fixed requirements only): where the literal instruction came from (who, when, which document or session).

**Editing rules**
- A change that does **not** change behavior (clearer wording, typo) edits the rule text in place.
- A change that **does** change behavior never edits a rule in place: the old rule gets status `removed`, a new rule with a new ID is added, and a decision record links both. This keeps tests, IDs and the changelog meaningful.
- A literal `|` inside a table cell is written as `\|`.
- Literal material that belongs to a fixed requirement (a format description, a sample file, the exact command line) is stored under `attachments/` in the same area and referenced from the row.

**Layer specs** use the same format. Layer rules are as language-independent as possible; concrete tools are listed in a separate section `## Current tools (replaceable)` after `## Rules`. Most layer rules use `Verify: review`.

### 3.4 Decision records (`decisions/`)

This is the established *Architecture Decision Record (ADR)* pattern, used here for both technical and domain decisions ("decision log"). One file per decision:

```markdown
# D00003 – Half fee for members joining from July

- Status: accepted
- Date: 2026-11-02
- Version: 1.2.0
- Origin: user
- Supersedes: D00001
- Rules: fees-3, fees-4

## Context
Monthly pro-rata billing (D00001) was too complicated for the treasurer.

## Decision
Two tiers only: full fee before July, half fee from July.

## Consequences
Slightly less fair for members joining in late June; accepted.

## Alternatives considered
- Monthly pro-rata (D00001) – rejected, see context.
```

Header fields (exactly these keys, in this order):

| Key | Values |
|---|---|
| `Status` | `accepted` \| `superseded by D<nnnnn>` \| `rejected` \| `shortcut` |
| `Date` | ISO date of the decision |
| `Version` | `unreleased` until the `release` skill replaces it with the version number |
| `Origin` | `user` (the user decided or demanded it) \| `ai` (the AI chose it on its own) |
| `Supersedes` | `—` or one or more decision IDs |
| `Rules` | `—` or the rule IDs this decision affects |

Rules:
- IDs are global per blueprint, five digits, ascending: `D00001`, `D00002`, … File name `D00003-short-kebab-title.md`. Beyond `D99999` the number simply gets longer.
- **IDs are allocated only by the CLI** (`sdd-amber decision new`, section 8.4), which scans the whole blueprint for the highest ID, creates the file from the template and regenerates the index. Models never pick a decision ID themselves.
- **Where the file lives:** in the `decisions/` folder of the area or layer of the first rule listed under `Rules`; if no rule is listed, in the area or layer the decision is mainly about. Other areas reference the decision by ID only. `sdd-amber decision show D00003` finds a record wherever it lives.
- **When a record is required:** whenever alternatives existed and one was chosen (by the user or the AI); whenever a rule is removed or replaced; whenever a known workaround is accepted (`shortcut`); whenever a preset is adopted; whenever a rebuild chooses technology.
- **Never delete or rewrite old decisions.** After creation, only two things may change in a record: its `Status:` line (to `superseded by D<nnnnn>`) and its `Version:` line (once, from `unreleased` to a version number, by `release`). When a decision is superseded, set `Supersedes:` in the new record. Links work in both directions; `validate` checks that.
- `decisions/index.md` is a table `ID | Title | Status | Version`. It is **generated** by the CLI (`sdd-amber index`) from the records and never edited by hand. `validate` reports a stale index. Claude reads the index first and opens individual records only when needed (via the `Decision` column in the spec).
- Status `shortcut` marks deliberate workarounds that a rebuild **may** improve. This is one of the most valuable pieces of information for a rebuild.
- `Origin: ai` marks choices the AI made on its own; a rebuild may improve them. `Origin: user` choices are kept unless the user decides otherwise.
- Superseded and rejected decisions are read only when Claude is about to reintroduce something — to avoid redoing what was already rejected.
- If two git branches allocate the same ID, `validate` reports the duplicate. The record that is not yet released (`Version: unreleased`) and was merged later is renumbered with `sdd-amber decision renumber <old-id>` (allowed only for unreleased records; the command updates all references).

### 3.5 The cross-cutting areas

- **`data/`** — the domain model: entities, their attributes, relationships, invariants and lifecycle, described language-independently (no DTO class names). Plus, very important: **which persisted data must survive a rebuild** (existing database, files, formats) and any migration requirements. A rebuild must never silently lose existing user data.
- **`api/`** — every interface the software *offers*: REST (with `openapi.yaml` or `openapi.json` as the exact contract), CLI commands and flags, file formats it writes, events/messages it emits. These are contracts: a rebuild must keep them exactly unless the user decides otherwise.
- **`integrations/`** — everything external the software *uses*: external programs/commands it executes (exact command lines, expected exit codes and outputs), third-party services, files it reads, environment variables, configuration. These are also contracts.

**Golden files.** For important inputs/outputs, store example input and expected output under `behavior/<area>/examples/<case-name>/` (for interfaces: `behavior/api/examples/<case-name>/`). They are used by the hard checks in `rebuild` and `review`. One folder per case:

```
examples/bank-export-basic/
├── case.json
├── input.csv            ← any name; optional
└── expected.xml         ← any name
```

```json
{
  "description": "Bank export for two adult members.",
  "rules": ["fees-F1"],
  "input": "input.csv",
  "expected": "expected.xml",
  "compare": "bytes",
  "args": { "format": "xyz" }
}
```

- `compare`: `bytes` (default, byte-identical), `text` (identical after normalizing line endings to `\n`), or `json` (same data, ignoring key order and whitespace).
- `args` is free-form and passed to the project's golden adapter.
- The case folder is language-independent. How the software is invoked is technology: the project configures a **golden adapter** in `amber.json` → `goldenCommand` (section 3.11), a command that receives the case folder and writes the actual output to a given file. Without an adapter, golden cases are reported as *unverified* (section 8.3).

### 3.6 Other behavior aspects every spec should consider

`overview.md` and the area specs should cover, where relevant: domain rules; inputs and outputs; UI flows (what the user can do and see, not how it looks); error behavior (invalid input, network failure, corrupt files); permissions and roles; non-functional requirements (performance, data volume, security); data that must be preserved.

### 3.7 Layers

Layers are recorded continuously, exactly like behavior, but at rebuild time the user chooses per layer: **keep** (the rebuild must follow it) or **free** (the rebuild may decide anew). Appearance goes into `layers/design`, never into behavior: "There is a delete button" is behavior; "The delete button is red" is design.

- `layers/tech` holds classic ADRs (language, frameworks, database, architecture style).
- `layers/docs` holds the *rules* for documentation; the documentation itself lives in `docs/` and is an output.
- `layers/linting` holds language-independent quality rules plus the current tools (replaceable). If the language changes in a rebuild, the rules stay and the architect picks matching tools (e.g. Ruff → Clippy + rustfmt) and records a decision.
- `layers/design/screenshots/` holds images. Scripts never read them; the reviewer and verifier may look at them.
- New layers (e.g. `accessibility`) can be added at any time by running `sdd-amber layer add <name>`, which creates the folder with the standard files from the templates, registers it in `amber.json` → `layers` and refreshes the generated list in `.amber/README.md`.
- **A layer set to *free* is not deleted in a rebuild.** Its old rules and decisions are copied as history; the architect supersedes them through normal decision records (section 5.10, phase 1). This keeps the reasons and the shortcuts visible.

### 3.8 The inbox

`inbox/` is the single place for everything that is not decided yet. Both humans and skills write into it; only `resolve` empties it.

- **Humans** drop free-form notes there: ideas, corrections, "the export must also support CSV", or fundamental new technical requirements. Writing a note into the inbox is the recommended way to change the blueprint deliberately. A human note needs no header and no special file name.
- **`requests.md` is the standard place for the user's wishes.** `init` creates it from a template, so the user never has to guess where new features, changes or corrections go. The user writes below the comment, in their own words, as much or as little as they like (several wishes in one file are fine), then runs `/sdd-amber:resolve`. Other files in the inbox remain allowed. Template (exactly this content; it contains no example wishes):

  ```markdown
  # Requests

  <!-- Write new features, changes or corrections below this line, in your own words.
       Several wishes are fine. Then run /sdd-amber:resolve.
       This file is emptied again once its content has been taken over. -->
  ```

  - `requests.md` is **pending** when its content differs from the template after normalising whitespace; otherwise it is **blank**.
  - At the start of every `resolve` round, `sdd-amber inbox take-requests` moves the content of a pending `requests.md` into a new inbox file `request-<date>-<n>.md` (header `source: human`, `kind: note`, the text below the comment unchanged) and resets `requests.md` to the template. The user can therefore keep writing new wishes while questions about earlier ones are still open.
  - The taken-over file is processed like any other note; when it is archived, the audit event's `Source` names the archived copy (`inbox:archive/<date>/request-<date>-<n>.md`). The audit event does not contain the user's wording, only the requirements derived from it (section 3.14).
  - One note may contain several features. The resolver splits it into one feature per group of related wishes, each with its own audit event; a correction or a technical note in the same file is handled like a separate note.
  - If `requests.md` is missing, `validate` warns and `init --repair` (or `sdd-amber init-blueprint --repair`) recreates it. Claude may write into it when the user says "put this into the requests".
- **Feature requests** are human notes too. For a larger feature, the user writes the wish into the inbox (or asks Claude to do it: "put a family discount into the inbox"), runs `resolve` to clarify it, and only then asks Claude to build it (section 6.2, path B). A note may carry `kind: feature` in its header; without a header, the resolver decides from the content whether it describes new behavior.
- **Skills and agents** drop findings there: `extract` results, `review` findings, rebuild assumptions and verification reports, preset conflicts, migration notes.
- `questions.md` is generated by `resolve`: numbered questions with context and suggested answers, so the human can answer inline.
- **The inbox is "empty"** when `inbox/` contains no file other than the `archive/` folder, the generated `status.json`, and a **blank** `requests.md`. `inbox/archive/` is never read by any skill, agent or script (except to move files into it); the user may delete it at any time.

**Header.** Every inbox file written by a skill, agent or script starts with this header. A file without a header is treated as `source: human`, `kind: note`, `date:` file modification date, `areas:` empty.

```markdown
---
source: extract
date: 2026-12-21
kind: finding
areas: fees, members
---
```

- `source`: `human` | `extract` | `review` | `rebuild` | `presets` | `migrate` | `resolve` | `hook`
- `kind`: `note` | `feature` | `finding` | `question` | `report`
- `areas`: comma-separated area or layer IDs; may be empty.

**Finding format.** Files of kind `finding` consist of finding blocks, so that `resolve` can de-duplicate and group them mechanically:

```markdown
### F-fees-02-014: Members joining from July pay half the yearly fee
- Area: fees
- Type: rule
- Class: intended
- Evidence: src/fees/calc.py:42 (comment "half fee from July, asked by treasurer"); tests/test_fees.py:88
- Proposed text: Members joining from July onwards pay half the yearly fee.
- Reason: Late joiners should not pay for months they cannot use (derived from the comment).
- Notes: The code compares against month >= 7.
```

- The ID is `F-<chunk-or-source>-<n>` and only needs to be unique within the inbox.
- `Type`: `rule` | `fixed-requirement` | `contract` | `data` | `layer:<layer-id>` | `decision` | `test-proposal` | `problem`
- `Class` (for extracted items): `intended` | `unclear` | `suspicious` (section 5.3).
- `Evidence` is mandatory: file and line, or session date, or "none".
- `Reason` is optional: the business reason if the evidence states or clearly implies one, marked "(derived …)" when it was concluded and not stated.

**`questions.md` format:**

```markdown
---
source: resolve
date: 2026-12-21
kind: question
areas: fees
---

## Q7 [fees] Should late joiners pay half the fee or a monthly share?
- Select: one
- Context: The code halves the fee from July. A comment mentions the treasurer.
- Evidence: src/fees/calc.py:42; extract-fees-02.md#F-fees-02-014
- Options:
  - a: half fee from July
  - b: monthly pro rata
  - c: full fee always
- Suggested: a
- Answer:

## Q8 [fees] Accept these 3 extracted rules as written?
- Select: many
- Context: Rules found in the code with clear evidence. Tick the ones to accept; unticked ones become individual questions in the next round.
- Evidence: extract-fees-02.md
- Options:
  - a: A child pays 30 EUR per year. (F-fees-02-003)
  - b: An adult pays 60 EUR per year. (F-fees-02-004)
  - c: Members joining from July onwards pay half the yearly fee. (F-fees-02-014)
- Suggested: a, b, c
- Answer:

## Q9 [fees] What is the exact name of the bank export format?
- Select: text
- Context: fees-F1 requires a literal format name.
- Evidence: session 2026-03-10
- Suggested: —
- Answer:
```

- **Question IDs** are `Q<n>`. They are **unique for the whole lifetime of the blueprint** (never reused, also not after archiving), so that other programs can refer to a question safely. They are allocated only by the CLI from the counter `amber.json` → `counters.question`: the resolver writes new questions with the heading `## Q? [area] …`, and `sdd-amber inbox number` (run by `resolve` right after the resolver) replaces every `Q?` with the next free ID.
- **`Select`** is mandatory: `one` (exactly one option), `many` (any number of options, including none), or `text` (free text only, no `Options` list).
- **Options** are one per line, `  - <key>: <label>`. Keys are lowercase letters `a`–`z` in order; a question has at most 26 options. Labels are single-line text.
- **Answer grammar** (one line, case-insensitive keys):
  - `Select: one` → one key, e.g. `Answer: b`;
  - `Select: many` → keys separated by commas, e.g. `Answer: a, c`; `Answer: none` selects nothing;
  - `Select: text` → any single-line text;
  - for `one` and `many`, `Answer: other: <text>` gives a free-text answer instead of options;
  - for every kind: an empty `Answer:` means unanswered; `Answer: skip` defers the question to a later round; `Answer: drop` discards the underlying items without changing the blueprint.
- An answer that does not match the grammar (unknown key, two keys for `one`) is reported by `sdd-amber inbox status` as *invalid* and is treated as unanswered.
- Humans answer by editing the `Answer:` line. Programs answer either the same way or, preferably, with `sdd-amber inbox answer` (section 8.4), which validates the answer.

#### 3.8.1 `inbox/status.json` (machine-readable inbox state)

So that other software (an editor extension, a dashboard, a CI job, a chat bot) can see whether the user has to act and can answer questions, the CLI maintains `inbox/status.json`. It is **generated, never edited by hand, and never committed** (listed in `.amber/.gitignore`). `questions.md` remains the source of truth; `status.json` is a view of it.

```json
{
  "schema": "sdd-amber/inbox-status",
  "schemaVersion": 1,
  "generatedAt": "2026-12-21T08:15:00+01:00",
  "blueprintRoot": "/home/me/work/club-manager",
  "state": "needs-user",
  "counts": {
    "questionsUnanswered": 2,
    "questionsAnswered": 1,
    "questionsInvalid": 0,
    "questionsSkipped": 0,
    "itemsUnprocessed": 1,
    "requestsPending": false
  },
  "nextAction": {
    "who": "user",
    "what": "answer-questions",
    "command": "/sdd-amber:resolve",
    "hint": "Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve."
  },
  "questions": [
    {
      "id": "Q7",
      "area": "fees",
      "title": "Should late joiners pay half the fee or a monthly share?",
      "select": "one",
      "options": [
        { "key": "a", "label": "half fee from July" },
        { "key": "b", "label": "monthly pro rata" },
        { "key": "c", "label": "full fee always" }
      ],
      "suggested": ["a"],
      "answer": null,
      "answerState": "unanswered",
      "context": "The code halves the fee from July. A comment mentions the treasurer.",
      "evidence": [
        { "path": "src/fees/calc.py", "line": 42 },
        { "path": ".amber/inbox/extract-fees-02.md", "anchor": "F-fees-02-014" }
      ],
      "source": { "path": ".amber/inbox/questions.md", "line": 9, "anchor": "Q7" },
      "answerCommand": ["sdd-amber", "inbox", "answer", "Q7", "--select", "<keys>"]
    }
  ],
  "items": [
    {
      "path": ".amber/inbox/family-discount.md",
      "source": "human",
      "kind": "feature",
      "areas": [],
      "date": "2026-12-21",
      "processed": false
    }
  ]
}
```

- **All paths** are relative to the blueprint root and use forward slashes; `blueprintRoot` is absolute. `anchor` is the heading ID inside the file (`Q7`, `F-fees-02-014`), so a program can open the file at the right place.
- **`state`**, computed in this order:
  1. `needs-user` — at least one question is unanswered or invalid (skipped questions do not count);
  2. `needs-resolve` — no question waits for the user, but answered questions, unprocessed inbox items or a pending `requests.md` exist, so `resolve` should run;
  3. `empty` — the inbox is empty (section 3.8);
  4. `idle` — only skipped questions are left.
- **`answer`** is `null` when unanswered; otherwise `{ "keys": [...] }`, `{ "text": "..." }`, `{ "other": "..." }`, `"skip"` or `"drop"`. `answerState` is `unanswered` | `answered` | `invalid` | `skipped` | `dropped`.
- **`answerCommand`** shows the argument list to answer the question with the CLI; `<keys>` or `<text>` is the placeholder to fill in.
- **When it is written:** by every CLI subcommand that changes the inbox (`inbox answer`, `inbox number`, `inbox archive`, `presets install`, `migrate`, …), by `sdd-amber inbox status --write`, by the `SessionStart` hook, and by the `PostToolUse` hook after Claude edits a file under `.amber/inbox/`. It is written atomically.
- **Staleness:** a file the user adds or edits by hand outside Claude is not seen until the next write. A program that needs certainty runs `sdd-amber inbox status --json`, which computes the same document live and also refreshes the file. The document contains `generatedAt` so programs can judge its age.
- **Schema stability:** fields are only added within `schemaVersion` 1; removing or changing a field raises `schemaVersion`. `docs/developer/blueprint-format.md` documents the schema, and the plugin ships it as a JSON Schema file (`templates/schemas/inbox-status.schema.json`).

### 3.9 `.amber/README.md` (the rulebook)

This file contains **all** working rules, so that `CLAUDE.md` needs only one reference. It is imported into the context of every session (section 3.10), so it must be compact: **at most 150 lines**; `validate` warns above that. It must contain at least:

1. What `.amber/` is (two sentences, for humans who don't know the plugin).
2. Precedence: `spec.md` > `decisions/` > anything else. `CHANGELOG.md`, `docs/` and source code are never sources.
3. The litmus test (section 1.3) and examples of what does and does not belong in a spec.
4. The routing procedure: before any change, read `behavior/overview.md`, pick the affected area(s), read only those `spec.md` files and the decision index entries referenced by the affected rules.
5. The feature workflow (section 6.2): spec first (status `planned`), tests red, code green, status `implemented` via `sdd-amber rules promote`, decision record if a choice was made.
6. How to record decisions (`sdd-amber decision new`) and supersede old ones.
7. How to record fixed requirements when the user gives a literal instruction.
8. That uncertain points go to the inbox, never silently into the spec.
9. That the plugin never commits or pushes.
10. The list of layers and areas in this blueprint.
11. The test tagging convention (section 3.11, `testRuleTagPattern`) with one example.
12. The exact phrase for a change without blueprint impact: `Blueprint unchanged: <reason>` (section 6.3).
13. The threshold table of section 6.2.1 (when the full workflow applies), in short form.
14. The architecture triggers T1–T5 of section 6.2.2, and that Claude then starts `/sdd-amber:architect` without asking.
15. That every feature request gets an audit event with a neutral summary and the atomic requirements (section 3.14) — never the user's own wording — created with `sdd-amber audit new` right after its rules are written.
16. That every rule needs its business reason in the `Rationale` section of its spec when one is known (section 3.3), and that reasons are never dropped or invented.

Structure of the file:

```markdown
# Working with this blueprint
<!-- amber:managed:start version=1 -->
… items 1–9 and 11–16: identical in every project, owned by the plugin …
<!-- amber:managed:end -->

## Areas and layers
<!-- amber:generated:start -->
… item 10: generated by `sdd-amber index` from overview.md and amber.json …
<!-- amber:generated:end -->

## Project-specific rules
… free text owned by the project; never touched by the plugin …
```

- The **managed** block is replaced as a whole by `migrate` when the plugin ships a newer rulebook. The **generated** block is rewritten by `sdd-amber index`. Everything else belongs to the project.
- The managed block must be written for models that tend to skip instructions: imperative sentences, the most important rules first, no explanations of history.

### 3.10 `CLAUDE.md` / `AGENTS.md` reference

`init` adds exactly one short block to each file (create the file if it does not exist; never duplicate the block; keep it idempotent by replacing everything between the two markers).

In `CLAUDE.md`:

```markdown
<!-- sdd-amber -->
This project uses sdd-amber. Before changing behavior, follow the rules in @.amber/README.md
<!-- /sdd-amber -->
```

In `AGENTS.md` (other tools do not understand `@` imports):

```markdown
<!-- sdd-amber -->
This project uses sdd-amber. Before changing behavior, read `.amber/README.md` and follow it.
<!-- /sdd-amber -->
```

- The `@.amber/README.md` import makes Claude Code load the rulebook into every session and re-inject it after compaction. This is deliberate: a pointer that the model has to follow voluntarily is the most likely instruction to be ignored. The 150-line limit of the rulebook bounds the token cost.
- **If `CLAUDE.md` imports `AGENTS.md`** (it contains a line `@AGENTS.md`), the block is still written to both files; in that case the `CLAUDE.md` block is the one with the import, and the `AGENTS.md` block is the plain one. The rulebook then appears once as content and once as a one-line pointer, which is harmless.
- If `CLAUDE.md` or `AGENTS.md` is a symbolic link to the other file, write the block once, using the `CLAUDE.md` form.

### 3.11 `amber.json`

```json
{
  "formatVersion": 1,
  "projectVersion": "1.2.0",
  "layers": ["design", "tech", "copy", "operations", "docs", "linting"],

  "areaPaths": { "fees": ["src/fees/**"], "members": ["src/members/**"] },
  "testPaths": ["tests/**"],

  "testCommand": ["npm", "test"],
  "testReport": { "format": "junit", "path": "reports/junit.xml" },
  "testRuleTagPattern": "\\[(?P<rule>[a-z][a-z0-9-]*-F?[0-9]+)\\]",

  "models": { "extract": "haiku", "resolve": "sonnet", "review": "opus", "architect": "opus", "judge": "sonnet", "tests": "sonnet", "implement": "sonnet" },

  "architecture": {
    "maxVariants": 3,
    "areaSpread": 3,
    "weights": { "coupling": 15, "cohesion": 15, "complexity": 15, "dependencies": 10, "changeEffort": 20, "testability": 15, "buildEffort": 10 },
    "tieMargin": 0.25
  },

  "lintOnEdit": false,
  "lintRules": [
    { "glob": "**/*.{ts,tsx,js}", "format": ["npx", "prettier", "--write", "{file}"], "lint": ["npx", "eslint", "--max-warnings", "0", "{file}"] }
  ],
  "lintCheckCommand": ["npm", "run", "lint"],

  "goldenCommand": null,
  "apiExportCommand": null,

  "presetSources": [],
  "installedPresets": {
    "docs-split": { "version": "1.0.0", "source": "built-in", "decision": "D00002" }
  },

  "hooks": { "sessionStart": true, "stopCheck": true, "testGuard": true },
  "extract": { "chunkTokens": 50000, "parallel": 4, "exclude": [] },
  "rebuild": { "maxAttempts": 3, "protectedPaths": [] },
  "resolve": { "confirmFeatures": false, "requireReasons": false },
  "counters": { "question": 9 }
}
```

| Key | Meaning |
|---|---|
| `formatVersion` | Integer. Used by `migrate` and by every skill, script and hook (section 5.8). |
| `projectVersion` | Last released version of the project, semantic versioning. `"0.0.0"` before the first release. |
| `layers` | The layer IDs of this blueprint. Must match the folders under `layers/`. |
| `areaPaths` | Maps area IDs to glob patterns of the source files that implement them. Used by the Stop hook and by `status`. If an area has no entry, a file belongs to the area when one of its path segments (folder name or file name without extension) equals the area ID. |
| `testPaths` | Glob patterns of all test files. Used by the test guard, the fingerprint and the tag scan. |
| `testCommand` | The command that runs the test suite, as an argument list. `null` if unknown. |
| `testReport` | `null`, or the location of a **JUnit XML** report that `testCommand` writes. With a report, scripts know the result of every single test ("precise mode"). Without it, scripts only know whether the whole command succeeded ("coarse mode", section 8.2). |
| `testRuleTagPattern` | Regular expression (Python syntax) with a named group `rule`. It is applied to test names in the JUnit report and to the text of test files. Default convention: the rule ID in square brackets in the test name, e.g. `test("[fees-3] half fee from July", …)`. For languages whose test names cannot contain brackets, the project chooses another pattern, e.g. `(?P<rule>[a-z][a-z0-9_]*_F?[0-9]+)__` with `_` instead of `-`; the scripts then translate `_` in the captured ID to `-`. |
| `models` | Model alias per non-rebuild skill and role (section 8.5): `extract`, `resolve`, `review`, `architect` (designs architecture variants and decides ties), `judge` (scores variants), `tests` and `implement` (the agents of `implement`, section 5.12). Allowed values: `haiku`, `sonnet`, `opus`, `fable`, `inherit`. |
| `architecture` | Settings for architecture comparisons (section 6.2.2): `maxVariants` (1–3), `areaSpread` (trigger T3), `weights` of criteria K2–K8 (any non-negative integers; the score is normalised by their sum), `tieMargin` (score difference below which two variants count as tied). |
| `lintOnEdit` | `true` enables linting after each edit (section 6.4). Set by the `linting` preset. |
| `lintRules` | List of `{ glob, format?, lint? }`. For an edited file, the first entry whose `glob` matches is used. `{file}` is replaced by the absolute path of the edited file. |
| `lintCheckCommand` | Optional command that lints the whole project. Used by `review` and by rebuild phase 4. |
| `goldenCommand` | `null`, or the golden adapter: an argument list containing the placeholders `{case}` (absolute path of the case folder) and `{actual}` (absolute path the adapter must write the actual output to). |
| `apiExportCommand` | `null`, or a command that prints the OpenAPI document of the running/implemented software as JSON to stdout. Used by `api-diff`. |
| `presetSources` | List of local directories that contain team presets (section 5.2). |
| `installedPresets` | Written by `presets`. Makes preset installation idempotent. |
| `hooks` | Switches for the individual hook behaviors. A missing key means `true`. |
| `extract` | Settings for `extract` (section 5.3). |
| `rebuild` | Settings for `rebuild` (section 5.10). |
| `resolve` | `confirmFeatures`: if `true`, `resolve` asks for a confirmation of every feature before writing its rules (section 5.4). `requireReasons`: if `true`, `resolve` asks for the business reason of every feature whose source states none. Both default to `false`. |
| `counters` | Written by the CLI only. `question`: the highest question number ever allocated (section 3.8). |

Rules for the file:
- **All commands are argument lists, never shell strings.** The scripts resolve the first element with the system's executable search (including `.cmd`/`.bat` on Windows) and start the process without a shell. This avoids quoting bugs and shell injection through file names.
- All paths and globs are relative to the project root and use forward slashes. Glob syntax: `*` (within one path segment), `**` (any number of segments), `?`, and `{a,b}` alternatives.
- Unknown keys are preserved when a script rewrites the file. The file is always written with two-space indentation and a trailing newline, with keys in the order shown above.
- **Command trust.** `testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand` and `apiExportCommand` are executed by scripts and hooks, possibly without a separate permission prompt. A blueprint cloned from somewhere else must not be able to run commands silently. Therefore the scripts execute these commands only if the SHA-256 hash of the canonical JSON of these five keys equals the hash stored in `.amber/.state/trust.json`. The hash is stored by `sdd-amber trust` (which prints the commands) and by the skills `init`, `presets` and `rebuild` after the user has seen and confirmed the commands. If the hashes differ, hooks skip the commands silently, skills stop and explain, and the `SessionStart` line says so (section 6.6).

### 3.12 `.amber/.state/` (local runtime state)

- Contains only data that can be thrown away at any time: the trust hash, the edit log of the Stop hook, the lint retry counter, extracted session history, backups made by `migrate`.
- It is ignored by git through `.amber/.gitignore` (content: the four lines `.state/`, `status.json`, `progress.json` and `inbox/status.json`). Creating that file is not a git write operation.
- Everything else in `.amber/`, including the rebuild files and `.lock-tests`, is meant to be committed by the user, so that an interrupted rebuild can be continued from another clone.

### 3.13 Format version

- This document defines **format version 1**.
- The plugin has a constant `SUPPORTED_FORMAT_VERSION`. A blueprint with a lower version needs `migrate`. A blueprint with a **higher** version was written by a newer plugin: every skill stops with "update the plugin", and every hook does nothing.

### 3.14 Audit trail (`.amber/audit/`)

The audit trail answers two questions at any time, for humans and for other software:
1. **Which requirements were asked for, and are they done?** Each feature the user asked for, as a neutral summary and a list of atomic requirements (rewritten, never the user's own wording), with the rules derived from it and their current implementation status.
2. **Which architecture decisions were made, and why?** Each architecture comparison with its trigger, the variants, the scores and the winner.

It is the project's history at the level of user requests; `spec.md` stays the current truth, `decisions/` the reasons per choice.

**Events.** The audit trail is a folder of numbered event files `E<nnnnn>-<kind>-<short-title>.md`. Event files are **immutable**: they are created once by the CLI (`sdd-amber audit new`, or automatically by other subcommands) and never edited or deleted. A later change to a feature is a new event that refers to the earlier one. IDs are allocated only by the CLI (highest existing ID + 1).

| Kind | Created when | Created by |
|---|---|---|
| `feature` | A user request for new or changed behavior leads to new rules: in path A right after the rules are written as `planned` (section 6.2, step 2), in path B when `resolve` applies a confirmed feature (section 5.4). | Claude via `sdd-amber audit new`; `resolve` |
| `feature-change` | The user changes or drops an earlier feature: rules are added to it, replaced or removed. `Relates to` names the earlier event(s). | Claude via `sdd-amber audit new`; `resolve` |
| `baseline` | `resolve` writes rules confirmed from `extract` (existing behavior). One event per `resolve` round, listing all rules accepted in that round. | `resolve` |
| `architecture` | An architecture comparison is recorded (section 5.11, step 7), and when the user prescribes a technology literally (section 6.2.2, "no comparison"). | `sdd-amber arch record`; Claude via `sdd-amber audit new` |
| `rebuild` | A rebuild finishes (section 5.10.2, "Done"): source version, layer choices, models, verification result, link to the report. | the rebuild CLI |

**Event file format:**

```markdown
# E00002 – Family discount

- Kind: feature
- Date: 2026-12-21
- Source: inbox:archive/2026-12-21/request-2026-12-21-1.md   (prompt | inbox:<path> | extract | comparison:<A-id> | rebuild)
- Areas: fees, members
- Rules: fees-7, fees-8, members-4
- Decisions: D00009
- Comparison: —
- Relates to: —

## Summary
A discount for large families on the yearly fee, where children count towards the family size.

## Business reason
The club wants to keep large families as members; several families left because the total fee was too high. (stated, lines 4–5)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00002.R1 | A family of at least three members receives a 20% reduction of its total yearly fee. | see business reason | lines 1–2 (merged duplicate) | fees-7 |
| E00002.R2 | Children are counted as family members for this reduction. | Families with children are the group that left. (stated, line 5) | line 2 | members-4 |
| E00002.R3 | The reduction is applied on the yearly invoice. | — (not stated) | line 3 | fees-2 (already covered), fees-8 |

## Readiness
All checks of section 5.4 passed. Decided by default: the reduction is applied after the half-year reduction (no order was stated).

## Derived rules
| Rule | Text when recorded |
|---|---|
| fees-7 | Families with 3+ members get 20% off the total. |
| fees-8 | The family discount is applied after the half-year reduction. |
| members-4 | A family is a group of members with the same billing address; children count. |

## Assumptions
- "Same billing address" defines a family (E00002.R1; no definition in the request).
- The discount is applied after the half-year reduction (E00002.R3; order not stated).
```

- **No user wording in the audit.** An event never contains the user's text verbatim, neither as a quote nor as a copied sentence. It contains a `Summary` (one or two sentences, written fresh) and the atomic requirements, which carry the same meaning in new wording (section 3.14.1). Literal values the user gave — numbers, names, formats, exact commands — are kept exactly; that is content, not wording.
- **References instead of text.** `Source` names where the request came from: the archived inbox note (`inbox:archive/<date>/<file>`), several notes separated by commas, or `prompt` for a direct prompt (path A). The `From source` column names the line numbers in that note (`lines 1–2`; with several notes `request-2026-12-21-1.md lines 1–2`). For `prompt` the column says `prompt`. The archived note keeps the original text for as long as the user keeps the archive; the audit does not depend on it.
- **`Business reason`** states why the feature is wanted, in new words, with its basis (`stated` with source lines, `derived`, or `not stated`). It is the feature-level counterpart of the `Rationale` entries in the specs, which `resolve` and path A write from it (section 3.3).
- **`Requirements` are the atomic requirements** (section 3.14.1). Each has a permanent ID `<event-id>.R<n>`, one clear sentence, its own reason where it differs from the feature's business reason, the source lines, and the rules that implement it. The chain is: source line → requirement → rule → test.
- **`Readiness`** records the result of the readiness check of section 5.4 and the defaults decided there (features applied by `resolve`; for path A: "path A, checked by Claude").
- `Derived rules` freezes the rule texts at recording time; the current texts are in the specs.
- An `architecture` event has the sections `## Question` (topic and trigger T1–T5, or "prescribed by the user"), `## Result` (one table: variant, title, final score, excluded or not; the winner marked), `## Why` (the two or three criteria that made the difference, with the judges' evidence, in a few lines), and links to `comparisons/A<nnnnn>/result.md` and the decision record. It is generated by `sdd-amber arch record`, not written by a model.
- Header keys are exactly the ones shown, in this order; unused keys hold `—`.

#### 3.14.1 Atomic requirements

Requests written by people are often long, repetitive, mix several wishes, and say some things only implicitly. Before rules are written, every request is turned into **atomic requirements**, automatically and without asking the user:

1. **Split.** Each requirement states exactly one verifiable expectation. A sentence with two expectations becomes two requirements.
2. **Merge duplicates.** Repetitions within the request, and across several inbox notes that belong to the same feature, become one requirement that lists all source lines. The merge is noted in the `From source` column.
3. **Rewrite clearly, in new words.** One sentence, active voice, concrete values, no "should probably", no implementation details (the litmus test of section 1.3 applies). The requirement must not reuse the user's sentences: the CLI rejects a requirement that equals a source line after normalisation, or that shares a run of eight or more consecutive words with the source (literal values in backticks are ignored for this check). Meaning must not change: where the source leaves room, the requirement keeps the user's value and the open point is settled by the readiness check of section 5.4 (a default or a question).
4. **Keep the why.** Every reason the source gives — a business case, a goal, a customer or legal need, a deadline, a problem the user wants to solve, often after "because", "so that", "otherwise" — is captured: as the feature's business reason, or as the reason of a single requirement. Reasons are never dropped as "not testable"; they go into the audit event and into the `Rationale` section of the affected specs (section 3.3), in new words but with the full substance. A reason that is only implied may be recorded as `derived`; no reason is invented.
5. **Classify** each requirement: behavior rule, fixed requirement (the user gave a literal value, format or command), layer rule (design, copy, …: goes to that layer), or out of scope (stated explicitly by the user as "not"; goes to the area's `Out of scope`).
6. **Match against the blueprint.** A requirement that existing rules already cover is mapped to those rules and marked "already covered"; it creates no new rule. A requirement that contradicts an existing rule or fixed requirement is a question trigger (section 5.4).
7. **Map to rules.** Every requirement maps to at least one rule (new or existing) or is marked out of scope. Every new rule is implied by at least one requirement. The CLI checks both directions when the event is created.

The same procedure applies in path A (Claude derives the requirements from the prompt before writing rules) and in path B (the resolver derives them from the inbox notes). The user is not asked to confirm the list; they can read it in the audit event at any time, and change it through a new note in the inbox (which becomes a `feature-change` event).

**Requirement status** is computed like the feature status, from the requirement's rules: `done`, `partial`, `planned`, `dropped`, or `covered` (all its rules existed before the request and are implemented).

**Status is computed, never written.** Whether a feature is done is not stored in the event (events are immutable). The CLI computes it from the current specs:
- A feature's **rule set** is the rules of its event plus the rules of every `feature-change` event that relates to it, in event order. Requirements marked "already covered" count with their existing rules.
- Per rule: the current `Status` in its `spec.md`. A rule that was later replaced counts through its replacement (found through the decision that removed it).
- **Feature status:** `done` — every non-removed rule of the set is `implemented` or `shortcut`; `partial` — at least one is, but not all; `planned` — none is; `dropped` — every rule of the set is `removed` (or a `feature-change` event drops the feature); `done-with-shortcuts` — `done`, with at least one `shortcut`.
- `implemented` is reached only through `sdd-amber rules promote` (green tagged tests) or through `resolve` for existing behavior, so `done` means "verified by tests", except for `Verify: review` rules, which the index marks separately.

**`audit/index.json`** — generated by `sdd-amber index` (and by every subcommand that creates an event), deterministic (no timestamps, sorted by ID), so it can be committed and compared in reviews:

```json
{
  "schema": "sdd-amber/audit-index",
  "schemaVersion": 1,
  "blueprintRoot": ".",
  "features": [
    {
      "event": "E00002",
      "title": "Family discount",
      "date": "2026-12-21",
      "source": "prompt",
      "path": ".amber/audit/E00002-feature-family-discount.md",
      "summary": "A discount for large families on the yearly fee, where children count towards the family size.",
      "businessReason": { "text": "The club wants to keep large families as members; several families left because the total fee was too high.", "basis": "stated" },
      "sources": [ { "path": ".amber/inbox/archive/2026-12-21/request-2026-12-21-1.md" } ],
      "status": "partial",
      "changes": ["E00005"],
      "requirements": [
        { "id": "E00002.R1", "text": "A family of at least three members receives a 20% reduction of its total yearly fee.", "reason": null,
          "from": { "source": 0, "lines": [1, 2] }, "rules": ["fees-7"], "status": "done", "anchor": "E00002.R1" },
        { "id": "E00002.R3", "text": "The reduction is applied on the yearly invoice.", "reason": null,
          "from": { "source": 0, "lines": [3] }, "rules": ["fees-2", "fees-8"], "covered": ["fees-2"], "status": "partial", "anchor": "E00002.R3" }
      ],
      "rules": [
        { "id": "fees-7", "status": "implemented", "since": "unreleased", "verify": "test",
          "spec": ".amber/behavior/fees/spec.md", "anchor": "fees-7", "requirements": ["E00002.R1"] },
        { "id": "fees-8", "status": "planned", "since": "—", "verify": "test",
          "spec": ".amber/behavior/fees/spec.md", "anchor": "fees-8" }
      ],
      "counts": { "implemented": 1, "shortcut": 0, "planned": 1, "removed": 0, "reviewOnly": 0 },
      "decisions": ["D00009"],
      "releasedIn": null
    }
  ],
  "architecture": [
    {
      "event": "E00003",
      "title": "Storage for multi-club operation",
      "date": "2026-12-21",
      "trigger": "T2",
      "comparison": "A00001",
      "result": ".amber/layers/tech/comparisons/A00001/result.md",
      "decision": "D00012",
      "winner": "b",
      "variants": [
        { "id": "a", "title": "SQLite per club", "score": 3.4, "excluded": false },
        { "id": "b", "title": "One PostgreSQL database", "score": 4.1, "excluded": false },
        { "id": "c", "title": "Document store", "score": null, "excluded": true }
      ],
      "passesAgreed": true,
      "path": ".amber/audit/E00003-architecture-storage.md"
    }
  ],
  "baselines": [ { "event": "E00001", "rules": 42, "path": ".amber/audit/E00001-baseline-from-extract.md" } ],
  "rebuilds": [],
  "rulesWithoutOrigin": ["events-3"],
  "summary": { "features": 1, "done": 0, "partial": 1, "planned": 0, "dropped": 0, "architectureDecisions": 1 }
}
```

- All paths relative to the blueprint root, forward slashes; `anchor` is the rule ID (Markdown anchor in the spec).
- `summary` is the event's summary; `sources` lists the source notes (an empty list for `prompt`). The index never contains the user's wording.
- `businessReason.basis` and `requirements[].reason` follow section 3.3 (`reason: null` means the feature's business reason applies). Every rule object also carries `rationale` (the text of its `Rationale` entry, or `null`) so a program sees the why next to each rule.
- `requirements[].from` names the source (index into `sources`) and its line numbers (`null` for `prompt`); `anchor` is the requirement ID in the event file. Every rule also lists its requirements in reverse (`rules[].requirements`), so a program can go from a rule back to the user's words.
- `releasedIn` is the version in which the last rule of the feature was released (from the rules' `Since`), or `null`.
- `rulesWithoutOrigin` lists non-removed rules in `behavior/` that no event mentions (for example rules written by hand). `validate` reports them as warnings.
- `audit/index.md` shows the same content as two tables (features with status; architecture decisions with winner and score) for humans.
- The schema is shipped as `templates/schemas/audit-index.schema.json`; fields are only added within `schemaVersion` 1.

---

## 4. Plugin layout (the plugin repository itself)

### 4.1 Directory layout

```
sdd-amber/
├── .claude-plugin/
│   ├── plugin.json
│   └── marketplace.json           ← lets users install from this repository (verify V5)
├── .amber/                        ← the plugin's own blueprint (bootstrap step 1)
├── README.md                      ← short: what, install, main commands, link to docs
├── CHANGELOG.md
├── LICENSE
├── docs/
│   ├── user/
│   │   ├── index.md
│   │   ├── concepts.md            ← blueprint, areas, layers, rules, decisions, inbox
│   │   ├── phases.md              ← the lifecycle with diagrams (section 7)
│   │   ├── workflow-new-project.md
│   │   ├── workflow-existing-project.md
│   │   ├── workflow-daily-development.md
│   │   ├── workflow-rebuild.md
│   │   ├── presets.md
│   │   ├── architecture-comparison.md
│   │   ├── traceability.md
│   │   ├── skills-reference.md    ← every skill: purpose, when, inputs, outputs, example
│   │   ├── configuration.md       ← amber.json, models, permissions, hooks
│   │   ├── faq.md
│   │   └── troubleshooting.md
│   ├── developer/
│   │   ├── index.md
│   │   ├── architecture.md
│   │   ├── blueprint-format.md    ← exact file formats, format version
│   │   ├── hooks.md
│   │   ├── scripts.md
│   │   ├── agents.md
│   │   ├── writing-presets.md
│   │   ├── testing.md
│   │   └── contributing.md
│   └── integration/               ← control by other systems, no human in the loop (section 8.6)
│       ├── index.md
│       ├── overview.md
│       ├── files.md
│       ├── references.md
│       ├── cli.md
│       ├── headless-skills.md
│       ├── recipes.md
│       ├── schemas.md
│       ├── troubleshooting.md
│       ├── examples/              ← runnable example scripts, tested against examples/club-manager
│       └── agentcore/             ← reference integration: Claude Agent SDK on Amazon Bedrock AgentCore (section 11.1)
│           ├── README.md
│           ├── architecture.md
│           ├── agent.py
│           ├── actions.py
│           ├── workspace.py
│           ├── client.py
│           ├── settings.json
│           ├── Dockerfile
│           ├── requirements.txt
│           ├── schemas/
│           │   ├── agentcore-request.schema.json
│           │   └── agentcore-response.schema.json
│           └── tests/
├── skills/
│   ├── init/SKILL.md
│   ├── presets/SKILL.md
│   ├── extract/SKILL.md
│   ├── resolve/SKILL.md
│   ├── status/SKILL.md
│   ├── review/SKILL.md
│   ├── release/SKILL.md
│   ├── migrate/SKILL.md
│   ├── rebuild-config/SKILL.md
│   ├── implement/
│   │   └── SKILL.md               ← short orchestrator loop (like rebuild)
│   ├── architect/
│   │   ├── SKILL.md
│   │   └── rubric.md              ← the scoring rubric of section 6.2.2, read by the judge
│   └── rebuild/
│       ├── SKILL.md               ← short orchestrator loop only
│       └── phases/                ← one instruction file per rebuild step
├── agents/
│   ├── amber-extractor.md
│   ├── amber-resolver.md
│   ├── amber-architect.md
│   ├── amber-test-writer.md
│   ├── amber-implementer.md
│   ├── amber-verifier.md
│   ├── amber-reviewer.md
│   └── amber-judge.md
├── hooks/
│   └── hooks.json
├── bin/
│   ├── sdd-amber                  ← POSIX shell launcher (section 4.4)
│   └── sdd-amber.cmd              ← launcher for cmd.exe / PowerShell
├── scripts/
│   └── sdd_amber/                 ← Python package: the CLI and all hook logic (section 8)
├── templates/
│   ├── blueprint/                 ← skeleton of .amber/ used by init (NOT named .amber)
│   └── schemas/                   ← JSON Schemas of every JSON file and every --json output (section 8.6)
├── presets/
│   ├── docs-split/
│   └── linting/
├── examples/
│   └── club-manager/              ← example project with a complete .amber/ (section 10)
└── tests/                         ← tests for the CLI and the hooks
```

Skills may reference their own supporting files (templates, checklists, examples) in their skill folder. Keep each `SKILL.md` focused and **under 200 lines**; put long reference material in separate files the skill reads only when needed. The most important instructions of every `SKILL.md` come first (they are what survives compaction).

The template folder is named `templates/blueprint/`, not `.amber/`, so that the blueprint discovery of section 3.0 never mistakes it for a blueprint.

### 4.2 Manifest

`.claude-plugin/plugin.json`:

```json
{
  "name": "sdd-amber",
  "version": "0.1.0",
  "description": "Spec-driven development: keeps the what and why of a project in .amber/ and can rebuild the software from it.",
  "author": { "name": "<owner of the repository>" },
  "license": "<SPDX id of the LICENSE file>",
  "keywords": ["spec-driven-development", "blueprint", "adr", "tdd", "rebuild"]
}
```

- `version` must be increased with every release of the plugin, otherwise users do not receive the update.
- Components are found by the standard layout; do not list them in the manifest.
- `claude plugin validate . --strict` must pass.

### 4.3 Script language

- **Python 3.9+, standard library only.** No third-party packages, no installation step, no network access. This is a decision (Appendix A).
- Reasons: one language for all scripts and hooks; JSON, hashing, regular expressions, XML (JUnit) and subprocess handling are in the standard library; available on macOS, Linux, WSL and Windows.
- Consequence: the standard library cannot read YAML. YAML contract files (`openapi.yaml`) are only checked when the optional `yaml` module happens to be importable; otherwise the check is reported as *unverified* with the advice to store the contract as `openapi.json` (section 8.3). The plugin never installs anything.
- All plugin logic lives in the package `scripts/sdd_amber/` and is exposed through **one** command-line program with subcommands (section 8). This gives one permission rule, one parser for the blueprint, and one place for cross-platform handling.

### 4.4 Launcher

`bin/sdd-amber` is a small POSIX shell script; `bin/sdd-amber.cmd` does the same for `cmd.exe`/PowerShell. The launcher:

1. Finds a Python interpreter by trying `python3`, `python`, and (on Windows) `py -3`, in this order, and accepts the first one for which `-c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"` succeeds. (On Windows, `python` can be a stub that opens the Microsoft Store; the test run catches that.)
2. Runs `python -m sdd_amber "$@"` with `PYTHONPATH` set to the plugin's `scripts/` directory, `PYTHONDONTWRITEBYTECODE=1` (nothing may be written into the plugin directory) and UTF-8 input/output (`PYTHONUTF8=1`).
3. If no interpreter is found: for normal subcommands, print one clear line to stderr ("sdd-amber needs Python 3.9 or newer on PATH") and exit with code 2. For `hook` subcommands, **exit with code 0 and no output**, except for `hook session-start`, which prints the same line to stdout once so the user learns about it. A hook must never break a session.
4. **Fast path for hooks:** before starting Python, the launcher checks in shell whether a blueprint exists (walk up from `$CLAUDE_PROJECT_DIR`, or from the current directory, looking for `.amber/amber.json`). If there is none, it exits 0 immediately. For the `hook pre-tool` subcommand it additionally exits 0 immediately when the tool is `Read`, `Grep`, `Glob` or `Bash` and none of the following is true: `.amber/rebuild-state.json` exists, `.amber/.state/implement-state.json` exists, `.amber/.lock-tests` exists, the hook input contains the text `amber-`. This keeps the cost of the hooks close to zero in projects and situations where they have nothing to do.

How the program is called:
- **In skills and agent prompts:** as the bare command `sdd-amber <subcommand>` through the Bash tool (the plugin's `bin/` is on its `PATH`). If the bare command is not found, use `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber" <subcommand>` (see V4).
- **In hooks:** `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber" hook <name>` (section 6.7).
- **Permissions:** every skill declares `allowed-tools: Bash(sdd-amber *)`. For subagents and for use outside the skills, `docs/user/configuration.md` explains that Claude Code asks for permission the first time and how to allow the command permanently with the rule `Bash(sdd-amber *)` in `.claude/settings.json` or `.claude/settings.local.json`. Because the rule names the bare command, it stays valid across plugin updates.

---

## 5. Skills (complete list and specifications)

### 5.0 Rules for every skill

**Start.** The first action of every skill is `sdd-amber preflight --skill <name> --json`. It reports, without any model reasoning:

- whether a Python interpreter and a blueprint were found, and the blueprint root,
- the format version check (`ok` | `needs-migrate` | `too-new`),
- whether the `CLAUDE.md` reference block with the rulebook import is present,
- the command trust status (section 3.11),
- the number of open inbox items and of answered/unanswered questions,
- whether a rebuild is in progress (`rebuild-state.json`) and its step.

The skill then acts on the result:

- No blueprint → every skill except `init` stops and points to `/sdd-amber:init`.
- `needs-migrate` → every skill except `migrate` and `status` stops and points to `/sdd-amber:migrate`.
- `too-new` → every skill stops and says the plugin must be updated.
- Rulebook import missing → the skill reads `.amber/README.md` itself before doing anything else (and `status` reports the missing block). If the import is present, the rulebook is already in context and is **not** read again.

**Always.** Every skill follows the token economy (section 1.3, no. 8); never performs git write operations; never changes anything outside the project root except where this document says so (`rebuild-config` creates the rebuild target); ends with a short summary of what changed and what the next step is (as a concrete command the user can type).

**Frontmatter.** Each `SKILL.md` has this frontmatter. `description` says what the skill does and when to use it, in at most 300 characters.

| Skill | `disable-model-invocation` | `argument-hint` |
|---|---|---|
| `init` | `true` | `[project description]` |
| `presets` | `true` | `[preset-name …]` |
| `extract` | `true` | `[area] [--no-history]` |
| `resolve` | `false` | — |
| `status` | `false` | `[--area <name>]` |
| `review` | `false` | `[--area <name>] [--model <alias>]` |
| `release` | `true` | `[version]` |
| `migrate` | `true` | — |
| `rebuild-config` | `true` | — |
| `rebuild` | `true` | — |
| `architect` | `false` | `[topic]` |
| `implement` | `true` | `[--area <id>] [--feature <E-id>] [<rule-id> …]` |

- All skills declare `allowed-tools: Bash(sdd-amber *)`.
- `architect` is deliberately model-invocable: Claude starts it on its own when a trigger of section 6.2.2 applies, so architecture comparisons happen without a dialog.
- Skills with `disable-model-invocation: true` change a lot or cost a lot; only the user may start them. Their descriptions do not occupy context. One skill never starts such a skill; it tells the user the command instead.
- No skill uses `context: fork`.

**Asking the user.**
- Use Claude Code's interactive question tool for choices. Respect its limits (expected: at most 4 questions per call and 2–4 options per question, see V3): ask long lists in several calls, and when a list has more options than fit, show the list as numbered text and ask for the numbers.
- Free-text input (for example the project description) is asked as a plain question in the conversation, not as multiple choice.
- **Only the skill itself (the main conversation) asks questions.** Subagents cannot ask; they return open points in their result or write them to the inbox.
- If the question tool is not available (non-interactive run, for example started headless by another system, section 8.6), use the skill's arguments, otherwise the documented default, and say in the summary which defaults were used. Never invent an answer about *meaning*; write an inbox item instead. Every skill that asks questions accepts its answers as a JSON file instead (`--answers <path>`, schema per skill in `templates/schemas/`), so another system can run it without a dialog.
- Every skill ends by writing its machine-readable result to `.amber/.state/last-run/<skill>.json` (section 8.6) in addition to the text summary.

**Subagents.** A skill starts a plugin agent by its full name (`sdd-amber:amber-…`) and passes the configured model as the `model` parameter of the Agent tool call (section 8.5). Every agent returns a short result (section 9); the skill never asks an agent to return file contents.

Skills are listed in the order a user typically meets them.

### 5.1 `init` — set up the blueprint

1. If no blueprint exists: creates `.amber/` from `templates/blueprint/` with all standard folders and files, `amber.json` (with `formatVersion`), `.gitignore`, an `inbox/` that contains only the template `requests.md`, and `behavior/overview.md` with placeholders. This is done by `sdd-amber init-blueprint`, not by the model writing files one by one.
2. Asks for a one-paragraph description of the project if it is new (plain question; or taken from the skill argument). For an existing codebase it runs `sdd-amber inventory --summary` instead and reads the root `README.md`.
3. Proposes initial areas (3–8, section 3.2) with one-line descriptions and keywords, lets the user confirm or change them, then creates them with `sdd-amber area add <name>` and fills `overview.md`.
4. Detects the test command, the test paths and a JUnit report possibility with `sdd-amber detect --json` (looks at `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pom.xml`/`build.gradle`, `Makefile`), shows the result, asks if unsure, and stores it in `amber.json`. Proposes `areaPaths` when the folder structure makes them obvious. Records command trust after the user confirmed the commands.
5. Adds/updates the reference block in `CLAUDE.md` and `AGENTS.md` (section 3.10; create them if missing; idempotent).
6. **If `.amber/` already exists:** does not overwrite anything; runs `sdd-amber validate`, reports what is missing (standard folders, files, reference blocks, `.gitignore`) and offers to add exactly those.
7. At the end, tells the user about `/sdd-amber:presets` (and, for existing codebases, `/sdd-amber:extract`), and that new wishes go into `.amber/inbox/requests.md`, followed by `/sdd-amber:resolve`.

Running `init` twice changes nothing.

### 5.2 `presets` — install standard practices

- Lists available presets from three sources. If the same preset `name` exists in several sources, the first source in this order wins and the others are shown as "shadowed":
  1. user presets in `~/.amber/presets/`,
  2. team presets in the local directories listed in `amber.json` → `presetSources` (for example a checkout of a team repository that the user keeps up to date; the plugin never clones or fetches),
  3. built-in presets in `${CLAUDE_PLUGIN_ROOT}/presets/`.
- The list is produced by `sdd-amber presets list --json` and shown with name, target layer, description, version, source, and whether the preset is already installed. The user selects one or more (multi-select; long lists as numbered text, section 5.0). Preset names given as skill arguments skip the selection.
- **Installing** a selected preset (`sdd-amber presets install <name>` does the file work):
  - **Target layer is empty** (its `spec.md` is identical to the template): writes the preset's `spec.md` content into the layer, creates a decision record "Adopted from preset `<name>` v`<version>`" (`Origin: user`), records the preset in `amber.json` → `installedPresets`, then performs the preset's setup steps and file copies after showing them and getting confirmation.
  - **Target layer already has content:** **never overwrites or merges.** Writes `inbox/preset-<name>-conflict.md` (kind `question`) with the differences between the layer and the preset, for `resolve`.
  - **Same preset and same version already installed:** does nothing.
  - **Same preset, different version installed:** treated like a filled layer (conflict file in the inbox).
- Setup steps and file copies never run without confirmation, and the user sees the exact commands and target paths first. Existing project files are never overwritten by a preset; a conflicting file is reported and skipped.
- Can be run any time, not only after `init`. Running it twice with the same selection changes nothing.

**Preset format:**

```
presets/<preset-name>/
├── preset.json
├── spec.md            ← content for the target layer (rules numbered from 1)
└── files/             ← optional files to copy into the project (with confirmation)
```

```json
{
  "name": "linting-strict",
  "layer": "linting",
  "version": "1.0.0",
  "description": "Linter and formatter after every edit, no warnings.",
  "variantOf": "linting",
  "setup": [
    { "description": "Install the linter as a dev dependency", "command": ["npm", "install", "--save-dev", "eslint", "prettier"] }
  ],
  "amberJson": { "lintOnEdit": true }
}
```

- Required: `name` (same pattern as area IDs), `layer`, `version` (semantic version), `description`. Optional: `variantOf`, `setup`, `amberJson`.
- `variantOf` names the preset this one is a variant of. Variants are listed under their base preset. Installing a variant while the base or another variant is installed follows the "different version installed" rule.
- `setup` is a list of commands as argument lists (never shell strings). `amberJson` is merged into `amber.json` (top-level keys only; existing values are shown to the user before they are replaced).
- A preset may contain `setup.<language>.json` files instead of a fixed `setup` when the steps depend on the project language (used by the built-in `linting` preset).

**Built-in presets to ship now:**

1. **`docs-split`** (layer `docs`):
   - Documentation lives in `docs/`, split into `docs/developer/` (everything a developer needs to extend the software) and `docs/user/` (how to use it).
   - Each of the two folders has an `index.md` listing all its documents with one-line descriptions.
   - The root `README.md` stays short: what it is, installation, the main commands/usage, and links into `docs/` for everything deeper.
   - Docs are outputs: user docs are derived from `behavior/`, developer docs from `layers/tech` and the code. They are updated whenever behavior or architecture changes.
2. **`linting`** (layer `linting`):
   - Rules (language-independent): a linter and a formatter run after every file change; no warnings allowed; consistent formatting is enforced; tools are installed as project dev dependencies via the language's package manager (never globally); tool configuration lives in the project.
   - Current tools: chosen by detecting the project language(s) with `sdd-amber detect` (e.g. JS/TS: ESLint + Prettier; Python: Ruff (lint + format); Rust: Clippy + rustfmt; Go: golangci-lint + gofmt). For a project with several languages, one `lintRules` entry per language. If no supported language is detected, the rules are installed, the tools section says "none chosen yet", and an inbox question is written. Record the choice as a decision.
   - Setup: install the tools (with confirmation) and enable the plugin's lint-on-edit hook for this project by setting `"lintOnEdit": true`, `lintRules` and `lintCheckCommand` in `amber.json`; then record command trust.
   - Heavy analysis tools (e.g. SonarQube) are not run on every edit; they belong to `review` or CI. Their findings may be put into the inbox.

Document in `docs/developer/writing-presets.md` how to create custom presets and variants (e.g. `docs-simple`, `linting-strict`, `linting-relaxed`).

### 5.3 `extract` — recover a blueprint from an existing project

Purpose: for projects that were developed without `sdd-amber`, reconstruct the blueprint **without inheriting accidental or bad choices**.

Sources, by reliability:
1. **The user's own past instructions** from Claude Code session history: `~/.claude/projects/<encoded-project-path>/*.jsonl`. Extract **only the user's messages** with the CLI (`sdd-amber history-extract`; never load whole transcripts, they contain large tool outputs). Literal instructions become candidate **fixed requirements**.
2. **Code comments and docstrings** — often explain intent and reasons.
3. **Interfaces and contracts** found in code: routes/OpenAPI, CLI definitions, file formats, external commands executed (search for process/exec/spawn/subprocess calls), environment variables, database schemas and migrations.
4. **Existing tests** — describe expected behavior.
5. **Config files** — linters, formatters, CI, Docker → `layers/linting`, `layers/operations`, `layers/tech`.
6. **The code itself** — for behavior that is not documented elsewhere.
7. **Git history** — low weight; use only commit messages that clearly state intent (`git log` is read-only).

**Session history: consent, privacy, retention.**
- Before reading the history, the skill explains that the folder lies outside the project and asks the user for consent (one question; the argument `--no-history` skips the source without asking).
- The extracted user messages are written to `.amber/.state/history/` (never committed), in files of at most `extract.chunkTokens`. Only derived findings go to the inbox. Session history can contain secrets: `history-extract` masks values that look like credentials (long random tokens, `key=`/`token=`/`password=` assignments, private-key blocks), and the extractor is instructed never to copy credentials into findings.
- The skill warns the user that Claude Code deletes old sessions after `cleanupPeriodDays` (default 30) and suggests raising that setting in `~/.claude/settings.json` (for example to `365`). The plugin does not edit that file itself.

**Procedure (must not overflow the context window):**
1. `sdd-amber inventory` inventories the repository (files, sizes, languages, likely areas by folder structure) and writes `inbox/extract-plan.md`: a list of chunks.
   - Files come from `git ls-files` (read-only) when the project is a git repository, so ignored files are skipped; otherwise from a directory walk. Always excluded: binary files, files larger than 1 MB, lock files, dependency and build folders (`node_modules`, `vendor`, `dist`, `build`, `target`, `.venv`, …), `.amber/`, and the globs in `extract.exclude`.
   - A chunk is a set of files (grouped by folder, then by likely area) whose estimated size (bytes ÷ 4) is at most `extract.chunkTokens` tokens (default 50,000). A single file larger than that becomes several chunks by line ranges.
   - The plan is a table: chunk ID, files or folder, estimated tokens, likely area, status (`todo` | `done` | `failed`), content hash.
2. The skill proposes areas and confirms them with the user (creating missing ones with `sdd-amber area add`).
3. For each chunk with status `todo`, the skill starts an **`amber-extractor` subagent** (cheap model by default, `amber.json` → `models.extract`). Each subagent reads only its chunk and writes its findings to `inbox/extract-<chunk-id>.md` in the finding format of section 3.8. At most `extract.parallel` (default 4) subagents run at the same time. The main context only receives each agent's short result, never the findings themselves. After each agent, the skill marks the chunk with `sdd-amber inventory --mark <chunk-id> done|failed`.
4. Every extracted item must be classified:
   - **intended** (evidence: user instruction, comment, test, documentation),
   - **unclear** (plausible but no evidence),
   - **suspicious** (looks accidental, a workaround or a bug).
   Include the evidence (file and line, or session date).
5. Nothing is written into `spec.md` directly. Everything goes to the inbox; `resolve` turns it into questions and, after the user answers, into specs and decisions.
6. The extractor records the reason of a rule when the evidence states or clearly implies one (comments, commit messages, the user's past instructions), as the finding's `Reason` (section 3.8). `resolve` carries it into the `Rationale` section with basis `stated` (the user said it) or `derived`.
7. The extractor proposes behavior tests for important intended rules (especially golden files for interfaces) as findings of type `test-proposal`.

**Partial, incremental and interrupted runs.**
- `extract <area>` processes only the chunks whose likely area is `<area>`.
- A later run re-inventories, keeps `done` chunks whose content hash is unchanged, and processes only new, changed, `todo` and `failed` chunks. This is also how an interrupted run continues.
- A chunk whose agent fails twice stays `failed` and is listed in the summary.

**Cost notice.** Before step 3, the skill tells the user the number of chunks, the estimated total input tokens and the model, and asks for confirmation when there are more than 20 chunks.

### 5.4 `resolve` — process the inbox

`resolve` works in rounds. One invocation does **apply** first and **ask** second; either part may have nothing to do. The reading and writing is done by the **`amber-resolver` subagent** (model `amber.json` → `models.resolve`), so that a large inbox never enters the main context. The skill itself only orchestrates, asks the user, and reports.

**Apply (if `questions.md` contains answered questions):**
- For each area with answered questions, a resolver subagent applies the answers: updates `spec.md` files (rules and their `Rationale` entries), creates/supersedes decision records (through `sdd-amber decision new`), marks fixed requirements, updates `overview.md`.
- Rules that describe behavior which already exists in the code (confirmed items from `extract`) are written with status `implemented`, `Since:` the current `projectVersion` (or `unreleased` if it is `0.0.0`). They show up in `status` as "without test" until a tagged test exists. All other new rules are written as `planned`. All rules confirmed from `extract` in one round are listed in one `baseline` event (section 3.14).
- Afterwards the skill runs `sdd-amber index` and `sdd-amber validate`, and archives the processed material with `sdd-amber inbox archive`: answered questions are removed from `questions.md`, inbox files whose items are all resolved are moved to `inbox/archive/<date>/`, and `questions.md` itself is archived when no question is left.
- Unanswered and `skip` questions stay. Partial answering is normal.

**Take over requests (always first):** the skill runs `sdd-amber inbox take-requests` (section 3.8). A pending `requests.md` becomes a normal inbox note and the file is reset.

**Ask (if unprocessed inbox files exist):**
- Resolver subagents read the inbox files (grouped by area with `sdd-amber inbox status --json`), de-duplicate, and append to `inbox/questions.md` in the format of section 3.8: questions with `Q?` headings, each with `Select`, context, evidence, options and a suggested answer. The skill then runs `sdd-amber inbox number` to assign the IDs.
- **Keep the human workload bounded:**
  - Items classified `intended` with evidence are not asked one by one. They are bundled into one `Select: many` question per area: "Accept these N rules as written?", with one option per rule, all suggested. Ticked rules are accepted; unticked rules become individual questions in the next round. Bundles larger than 26 rules are split into several questions.
  - Individual questions are written only for `unclear` and `suspicious` items, for contradictions between items, for preset conflicts, and for human notes that leave something open.
  - One round writes at most 25 questions. The rest stays in the inbox for the next round; the summary says how many remain.
- Human notes that are clear instructions need no question: the resolver applies the change directly in the same round (with a decision record where a rule is removed or replaced), unless a question trigger of the feature rules below applies or `resolve.confirmFeatures` is `true`.
- **Feature requests** (`kind: feature`, or a human note that describes new or changed behavior) are clarified, not built:
  - The resolver first groups the notes: notes that describe the same feature become one feature. Then it derives the atomic requirements (section 3.14.1), routes them to their area(s), holds them against the existing rules, fixed requirements and decisions, and drafts concrete, testable rules.
  - **Readiness check ("definition of ready").** `resolve` is the only place where a feature is clarified; `implement` never asks (section 5.12). Therefore every drafted rule is checked against this list before the feature may be applied:
    1. the expected result is stated with concrete values (amounts, limits, formats, texts that matter);
    2. inputs, and who or what triggers the behavior, are named;
    3. error and edge behavior is defined (invalid input, empty data, limits, missing permissions);
    4. permissions and roles are clear, where the area has any;
    5. interaction with existing rules is clear (order, priority, which rule wins);
    6. effects on persisted data and contracts are known, including migration of existing data;
    7. a behavior test can be written from the rule text alone, without asking anyone;
    8. architecture triggers T1–T5 (section 6.2.2) are checked. If one applies, `resolve` runs the architecture comparison (section 5.11) now, automatically and without questions, so the decision exists before anything is built;
    9. the business reason is recorded: every reason given in the source is captured (section 3.14.1, rule 4) and written into the `Rationale` section of the affected specs. A missing reason is recorded as `not stated` and is not by itself a reason to ask, unless `amber.json` → `resolve.requireReasons` is `true` (then one question per feature asks for it).
  - For each open point of the list the resolver first looks for a **defensible default**: a value or behavior that follows from the existing specs, decisions, layers or the obvious intent, and that does not change what the user asked for. Defaults are written into the rules and listed under `Readiness` in the audit event; they need no question.
  - It writes a question only when no defensible default exists, and always when (a) the wish allows several reasonable readings that lead to different behavior, (b) it contradicts an existing rule, a fixed requirement or an `Origin: user` decision, (c) it changes persisted data (`data/`) or a contract (`api/`, `integrations/`) incompatibly, or (d) a fixed requirement would have to be worded literally and the wording is missing. All questions of a feature are asked in the same round, so the user answers once.
  - A feature is **ready** when every point of the list is settled by the request, a default, or an answer. Only ready features are applied; their rules become `planned` and may be built by `implement`.
  - **If no question is needed, the feature is applied in the same round, without any confirmation** (least human interaction). If questions are needed, only those are asked; the rest of the feature waits for them and is applied in the round after the answers. A project that wants a confirmation of every feature sets `amber.json` → `resolve.confirmFeatures: true`; then the resolver also writes one `Select: many` question per feature with one option per drafted rule, all suggested.
  - When the feature is applied, the apply part writes the rules with status `planned` (and decision records where a choice was made) and creates a `feature` event (section 3.14) with a fresh summary, `Source:` the archived note(s) with line references, the atomic requirements with their mapping, and the readiness result. The user's wording is not copied into the event. If the note changes an earlier feature, the event is a `feature-change` with `Relates to`. Nothing is built by `resolve`.
- The skill uses the interactive question tool for the quick multiple-choice questions of the round where suitable (and then writes the answers into `questions.md` itself); long or nuanced questions stay in `questions.md` for inline answers.

`resolve` handles every kind of inbox content: human notes, feature requests, `extract` results, `review` findings, rebuild assumptions and verification reports, preset conflicts, migration notes.

Goal: an empty inbox ("everything resolved", definition in section 3.8). `rebuild-config` stops while the inbox is not empty, unless the user explicitly overrides it (section 5.9).

### 5.5 `status` — show where things stand

Runs `sdd-amber status` only and shows its output unchanged (no model reasoning, no additional reading). The script prints a summary and, per area:

- number of rules by status (`planned`, `implemented`, `shortcut`, `removed`) and number of `Verify: review` rules,
- rules without a tagged test (among `Verify: test` rules that are not `removed`),
- tests referencing unknown rule IDs,
- rules marked `implemented` or `shortcut` whose tests fail — only with `--run-tests` and a trusted `testCommand`; in precise mode per rule, in coarse mode as one overall result (section 8.2),
- superseded decisions still referenced by non-removed rules,
- rules without a `Rationale` entry and rules whose reason is `not stated`,
- `spec.md` files above 300 lines,

and for the whole blueprint: features by status from the audit trail (done, partial, planned, dropped) and the list of features that are not done, the number of architecture decisions, rules without origin, open inbox items and unanswered questions, changed files that belong to no area (if `areaPaths` are configured), validation errors, format version, command trust, a rebuild in progress.

Supports `--area <name>` (details for one area), `--run-tests` and `--json`. Without `--area`, only the summary table and the list of problems are printed, to keep the output small.

### 5.6 `review` — quality review

- Runs the **`amber-reviewer` subagent**: fresh context, no write access outside `.amber/inbox/` (enforced by the guard hook, section 6.5), configurable model (`models.review` or the `--model` argument; ideally different from the model that wrote the code).
- Before the agent starts, the skill runs the deterministic hard checks that apply outside a rebuild and hands their results to the agent: `sdd-amber validate`, `sdd-amber status --run-tests`, `sdd-amber api-diff`, `sdd-amber golden`, and `lintCheckCommand` if configured. Checks that cannot run are reported as *unverified*, not as passed.
- The agent checks: compliance with `layers/tech` decisions and fixed requirements, readability, security issues, error handling, consistency of code with specs, spec quality (litmus test violations, rules without examples, rules without a stated reason, code that defeats the stated reason of a rule, behavior described in a layer or design described in behavior), token economy of blueprint files (oversized specs), linting/static analysis results (including heavy tools like SonarQube if the project documents how to run them in `layers/linting`).
- Scope: the whole project by default; with `--area <name>` only that area and the files mapped to it. For large projects the skill reviews area by area with one agent each, to keep each agent's context small.
- Writes the report to `inbox/review-<date>.md` (kind `finding`, one finding block per issue, type `problem`, each with severity `high` | `medium` | `low` in the notes). If a report for the same date exists, a counter is appended (`review-<date>-2.md`). It never changes code or specs; `resolve` does that after the user decides.
- Recommended after a feature is finished or before a release; not after every small change.

### 5.7 `release` — version and changelog

- Determines changes since the last release **from the blueprint** with `sdd-amber changelog --json`: rules with `Since: unreleased` (added), rules that are `removed` by a decision with `Version: unreleased` (removed), and all decisions with `Version: unreleased` (changed, deprecated, security — classified by the model from the decision text).
- Proposes the next version (semantic versioning) and asks the user to confirm or change it (or takes it from the skill argument):
  - **major** — a non-removed rule or fixed requirement in `api/` or `integrations/` was removed or replaced, or a contract file (`openapi.*`, a golden case) changed incompatibly;
  - **minor** — new rules became implemented;
  - **patch** — nothing in the blueprint is unreleased (pure fixes). In this case the skill asks the user what was fixed; it may offer subjects from `git log` since the last release as suggestions, which the user confirms or edits.
  - While the version is below `1.0.0`, breaking changes raise the minor version. The first release is proposed as `0.1.0`.
- Writes the new section to `CHANGELOG.md` in the project root following *Keep a Changelog* (Added / Changed / Deprecated / Removed / Fixed / Security), newest first, creating the file with the standard header if it does not exist. Entries are written in user language from the rule texts, with the rule IDs in parentheses. Rules that belong to a `feature` event are grouped under the feature's title, so the changelog speaks in the user's terms.
- Then `sdd-amber changelog --apply <version>` replaces `unreleased` in the `Since` column of the affected rules and the `Version` line of the affected decisions, regenerates the indexes, and updates `projectVersion` in `amber.json`.
- Rules that are still `planned` are not part of the release. If the blueprint has validation errors, `release` stops.
- Does not bump version numbers in project files (`package.json`, …) unless the user confirms. Does not create tags or commits.
- `CHANGELOG.md` lives outside `.amber/` and is never used as a source (stated in `.amber/README.md`).

### 5.8 `migrate` — upgrade the blueprint format

- Compares `amber.json.formatVersion` with the plugin's `SUPPORTED_FORMAT_VERSION` and applies the migration steps in order (`sdd-amber migrate`; scripted, one function per version step). Reports changes; writes anything ambiguous to the inbox (`inbox/migrate-<date>.md`).
- Also replaces the managed block of `.amber/README.md` when the plugin ships a newer rulebook (section 3.9), even if the format version is unchanged.
- **Safety:** before changing anything, `sdd-amber migrate` copies the current `.amber/` (without `.state/` and `inbox/archive/`) to `.amber/.state/backup-<timestamp>/` and prints that path. `--dry-run` prints the planned changes without writing.
- If the blueprint is newer than the plugin, `migrate` stops and says the plugin must be updated.
- Every skill checks the format version at start (through `preflight`, section 5.0) and suggests `migrate` if outdated; the `SessionStart` line also mentions it.
- Format version 1 is the first version, so the first release ships the migration framework with no steps, and a test with a synthetic "version 0" fixture that proves the framework works.

### 5.9 `rebuild-config` — configure a rebuild (interactive)

`rebuild-config` runs in the **source project**. It asks the user (interactive question tool, section 5.0), writes the answers to `.amber/rebuild.md`, and creates the **rebuild target**: a new directory with a copy of the blueprint, in which the rebuild then runs.

**Preconditions, checked first (scripts):**
1. `sdd-amber validate` reports no errors. Otherwise stop.
2. **Inbox check:** if the inbox is not empty, stop and recommend `/sdd-amber:resolve`. The user may explicitly choose "continue anyway"; this is recorded as `inbox-override: yes`, and the open items are listed in the rebuild report.
3. Show from `sdd-amber status`: rules without a test and `Verify: review` rules. Explain that behavior without a test or golden file cannot be verified mechanically in the rebuild. Informational; the user decides whether to continue.

**Questions:**
1. **Layers:** for each layer, *keep* or *free*.
2. **Shortcuts:** list all rules with status `shortcut` and all decisions with status `shortcut` in areas and in layers set to *keep*. Options: *keep all as they are* (the rebuild reproduces the current behavior), or *stop* so the user can write the desired behavior into the inbox and run `resolve` first. Shortcuts in layers set to *free* need no question; the architect may improve them.
3. **Models per phase** (`architect`, `judge`, `tests`, `implement`, `verify`, `review`), e.g. `architect: opus`, `judge: sonnet`, `tests: sonnet`, `implement: sonnet`, `verify: sonnet`, `review: opus`. Offer the model aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit` (the model of the session). The expensive model is recommended for architecture only.
4. **Old code:** may it be used as *reference only* (default), or *not at all*? It may never be used as a template.
5. **Target location:** a new directory next to the project (recommended, e.g. `../my-project-rebuild`) or a separate folder inside the same repository. Never overwrite the old code in place. The target must not exist or must be empty, and must not contain the source project.
6. **Build order** of areas: proposes an order based on dependencies (`data` and areas others depend on first; `api` and `integrations` late); the user can change it. Areas whose spec is "Not applicable" and has no rules are left out.
7. **Pause after architecture** for human review: yes/no (recommended yes for the first rebuild).
8. **Run review at the end:** yes/no.

**`rebuild.md` format** (parsed by the CLI: `## ` headings, then `key: value` lines; the build order is a numbered list; unknown keys are an error):

```markdown
# Rebuild configuration
Created: 2026-12-21   Blueprint format: 1   Source version: 1.4.0

## Layers
behavior:          keep (always)
layers/design:     keep
layers/tech:       free
layers/copy:       keep
layers/operations: keep
layers/docs:       keep
layers/linting:    keep

## Models
architect: opus
judge:     sonnet
tests:     sonnet
implement: sonnet
verify:    sonnet
review:    opus

## Options
source:                /home/me/work/my-project
old-code:              reference-only
target:                ../my-project-rebuild
pause-after-architect: yes
review-at-end:         yes
shortcuts:             keep
inbox-override:        no

## Build order
1. data
2. members
3. fees
4. events
5. api
6. integrations
```

**Machine use.** `rebuild.md` stays the human-readable file. For other systems: `sdd-amber rebuild config --json` prints it as JSON, and `sdd-amber rebuild config --from <file.json>` writes `rebuild.md` from a JSON document with the same keys (validated against `rebuild-config.schema.json`), after running the same preconditions as the skill. `/sdd-amber:rebuild-config --answers <file.json>` does the same inside Claude Code.

**Creating the target.** After the user confirmed the summary, `sdd-amber rebuild scaffold` creates the target directory and:

- copies `.amber/` into it, **without** the contents of `inbox/` (the target gets a fresh template `requests.md`), without `.state/`, and without rebuild runtime files of an earlier rebuild; `rebuild.md` is copied;
- copies `CHANGELOG.md` if it exists (an output that continues) and writes the `CLAUDE.md`/`AGENTS.md` reference blocks;
- copies `audit/` unchanged (the history continues in the new project; because the rules are reset to `planned`, every feature shows as `planned` in the target and its status rises as the rebuild ticks rules off);
- sets the status of every `implemented` and `shortcut` rule to `planned` in the target blueprint (the code does not exist yet) and its `Since` value to `—`, and remembers the original status and `Since` value in `rebuild-state.json`, so that both are restored when the rule's test passes;
- if `layers/tech` is *free*: clears the technology-specific settings in the target's `amber.json` (`areaPaths`, `testPaths`, `testCommand`, `testReport`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) and sets `lintOnEdit` to `false`; the architect sets them again;
- copies no source code, no tests, no `docs/`.

`rebuild-config` ends by telling the user exactly how to start the rebuild:

1. make sure the plugin is enabled for the target directory (it is, if installed with user scope; otherwise install or enable it there),
2. open a new Claude Code session **in the target directory** — with `claude --add-dir <source>` if old code may be used as reference,
3. recommended: use a permission mode that accepts file edits, because the rebuild writes many files (explained in `docs/user/workflow-rebuild.md`, including which `Bash(...)` rules the run will ask for),
4. run `/sdd-amber:rebuild`.

Running the rebuild in a session of its own, inside the target, is deliberate: all writes stay inside the session's project, the new project has its own blueprint from the first minute, and the hooks protect exactly the directory being built.

### 5.10 `rebuild` — rebuild the software from the blueprint

`rebuild` runs in the **target directory** created by `rebuild-config`. If `.amber/rebuild.md` is missing, it stops and points to `/sdd-amber:rebuild-config`.

The user is **not** asked questions during the run, except at the optional pause after architecture. Permission prompts of Claude Code are outside the plugin's control (see `rebuild-config`, step 3 of the final instructions).

#### 5.10.1 The orchestrator loop

A rebuild is long. The conversation will be compacted, and after compaction only the beginning of the skill text is still available. Therefore the phase logic is **not** in the model's memory: it is a state machine in the CLI, stored in `.amber/rebuild-state.json`. `skills/rebuild/SKILL.md` contains, at the very top, only this loop:

1. Run `sdd-amber rebuild next --json`. It prints the current step, the area, the agent to start, the model to pass, the path of the step's instruction file under `${CLAUDE_PLUGIN_ROOT}/skills/rebuild/phases/`, the attempt number and the overall status. (On the first call it creates the state from `rebuild.md`.)
2. If the status is `done`, `paused` or `blocked`: report to the user and stop.
3. Read the step's instruction file. Start the named agent with the named model and the inputs the file lists. Wait for its short result.
4. Run `sdd-amber rebuild advance`. The CLI runs the **gate** of the step (deterministic checks). If the gate passes, the state moves to the next step. If it fails, the CLI prints what failed and increases the attempt counter; hand exactly that output to the agent in the next attempt.
5. Go to 1.

Rules for the orchestrator:
- **Never decide yourself which step is next or whether a step is finished.** Only the CLI moves the state.
- Do no rebuild work in the main conversation: no reading of specs, no writing of code. The main conversation only starts agents and runs the CLI. This keeps its context small enough for the whole run.
- After `rebuild.maxAttempts` (default 3) failed attempts, the CLI marks the step `blocked`. A blocked *code green* step does not stop the run: the area's remaining items stay unchecked and the run continues with the next area. Any other blocked step stops the run with status `blocked`; the user fixes the cause (usually via the inbox) and starts `/sdd-amber:rebuild` again, which resumes at the blocked step with the counter reset.
- An interrupted run (closed session, crash) is resumed by starting `/sdd-amber:rebuild` again in the target directory. The state file says where to continue.

#### 5.10.2 Steps, agents and gates

The step sequence is created from `rebuild.md`:
`0 setup` → [`1 variants` → `1 judge-1` → `1 judge-2` → [`1 judge-3`]] → `1 architecture` → [`1 pause`] → `1 skeleton` → for each area in build order: `2 red` then `3 green` → `4 refactor` → `5 verify` → [`6 review`] → `7 docs` → `done`.

Tests red and code green alternate **per area**: first the tests of an area are written and proven red, then that area is implemented until green, then the next area follows.

**Phase 0 — Setup (CLI only, no agent).**
- Parses `rebuild.md` and makes the configured model available per step (the model is part of the `next` output; section 8.5).
- Generates `.amber/rebuild-progress.md` from the blueprint: every rule ID of every area in the build order (including fixed requirements), every operation of the API contract (`api:<METHOD> <path>`), every golden case (`golden:<area>/<case>`), and every rule of every layer set to *keep* — each with an empty checkbox and its check type (`test`, `review`, `contract`, `golden`). Because a script generates it, nothing can be forgotten.
- **Guard self-test:** the instruction file tells the orchestrator to try to write the file `.amber/.guard-canary`. The guard hook must deny that write. *Gate:* the canary file does not exist. If it exists, hooks are not active in this session (plugin not enabled, or hooks disabled); the CLI deletes the file, and the run stops with an explanation, because test protection would not work.
- *Gate:* `validate` passes; `rebuild.md` is complete; the guard self-test passed.

**Phase 1 — Architecture comparison** (`amber-architect`, model `architect`; `amber-judge`, model `judge`).
- Runs when `layers/tech` is set to *free*. When it is set to *keep*, it runs only if filling a gap in `layers/tech` meets a trigger of section 6.2.2.
- The steps `1 variants`, `1 judge-1`, `1 judge-2` and, on disagreement, `1 judge-3` follow the procedure of section 5.11 for the topic "overall architecture", with all areas and all rules in scope. The change scenarios in the brief are taken from the planned rules and the most likely extensions named in the specs. Each step's gate is the corresponding CLI check (`arch metrics`, `arch score`).
- The winner is the starting point of the next step; the rejected variants are recorded under "Alternatives considered".

**Phase 1 — Architecture** (`amber-architect`, model `architect`).
- Elaborates the winning variant (if a comparison ran) into the full technical design.
- Reads `overview.md`, all specs including their `Rationale` sections (not decision histories unless needed), the layers set to *keep*, the previous content of the layers set to *free* (as history, not as requirements), and — only as reference, only if `old-code: reference-only` — the old code.
- Decides language, frameworks, structure, area-to-module mapping, data storage and migration of existing data, the test framework, the golden adapter, the API export, and tools for linting (if the language changes).
- Writes everything into the blueprint's `layers/tech` as rules and decision records (`Origin: ai`). The new software is documented from day one. For every layer set to *free*, the architect rewrites the layer's `spec.md` to the new truth: old rules that no longer apply get status `removed`, and old decisions are superseded by new records. Old records are never deleted.
- Sets in `amber.json`: `areaPaths` for every area in the build order, `testPaths`, `testCommand`, **`testReport` with a JUnit XML report** (a rebuild always runs in precise mode), `lintOnEdit`/`lintRules`/`lintCheckCommand` according to `layers/linting`, `goldenCommand` and `apiExportCommand` where golden cases or an API contract exist, and `rebuild.protectedPaths`: the test-runner configuration files that decide which tests run and how results are reported.
- The architect writes only inside `.amber/` (enforced by the guard hook).
- *Gate:* `layers/tech/spec.md` contains at least one non-removed rule; the settings listed above are present; `validate` passes. On passing, the CLI records command trust for the new commands (the user started the rebuild and the commands are printed in the summary).
- **Pause:** if `pause-after-architect: yes`, the state becomes `paused` and the orchestrator presents a summary (chosen technology, module mapping, data migration plan, the commands that were configured) and stops. The user continues by starting `/sdd-amber:rebuild` again, or first changes the decisions.

**Phase 1 — Skeleton** (`amber-implementer`, model `implement`).
- Creates the empty project skeleton: build files, dependencies, the test runner with JUnit output, lint and format tooling, the golden adapter and API export entry points as stubs. No domain logic.
- *Gate:* running `testCommand` produces a parseable JUnit report at the configured path (the exit code is ignored, because some runners fail on "no tests"). On passing, the CLI stores hashes of the `rebuild.protectedPaths` files and of the test-related keys of `amber.json`; from now on they are protected (section 6.5).

**Phase 2 — Tests red** (`amber-test-writer`, model `tests`), for the current area.
- Writes behavior tests from the area's spec, each tagged with its rule ID (section 3.11); tests for the area's golden cases and contracts. Tests exercise the software from the outside, through the interfaces and module boundaries defined in `layers/tech`.
- May only create and edit files under `testPaths`, and may not change files that are already locked (tests of earlier areas). Shared helpers needed later go into new files.
- *Gate (the red proof):*
  - every non-removed `Verify: test` rule and fixed requirement of the area has at least one tagged test in the test files (text scan);
  - after running `testCommand`, **no tagged test of this area is reported as passed** (a failing or erroring test is red; a run that fails before producing results, e.g. a compile error, is also red). A test that passes without code is invalid and must be fixed;
  - no tagged test of an earlier area that passed before fails now.
- On passing, the CLI stores a hash of every test file of this area (`fingerprint`) and appends the files to `.amber/.lock-tests`.

**Phase 3 — Code green** (`amber-implementer`, model `implement`), for the current area.
- Implements until the area's tests pass. **Must not modify test files.** This is enforced by the guard hook (section 6.5): the implementer cannot write under `testPaths`, to locked files, to protected paths, or to the blueprint (except the inbox). If the implementer believes a test is wrong, it writes an inbox item (`inbox/rebuild-test-doubt-<area>.md`) and moves on.
- A rule's checkbox in `rebuild-progress.md` is ticked **only by the CLI** when all tests tagged with that rule ID pass — never by the model. When a rule is ticked, the CLI also restores its original status (`implemented` or `shortcut`) in the spec.
- *Gate:* all tagged tests of the area pass; no previously passing tagged test fails; the fingerprint of all locked test files is unchanged; the protected hashes are unchanged.

**Phase 4 — Refactor** (`amber-implementer`, model `implement`): clean up with all tests green; linting rules applied; no test changes.
- *Gate:* every previously ticked test still passes; fingerprint and protected hashes unchanged; `lintCheckCommand` succeeds if configured.

**Phase 5 — Verification (hard checks: CLI + `amber-verifier`, model `verify`).**
- The verifier agent (fresh context, no write access except its verdict file and the inbox) checks what scripts cannot check: every `Verify: review` rule, every rule of the layers set to *keep* (design, copy, …), and the fixed requirements one by one. It writes `.amber/rebuild-verdicts.json`: per item `pass` | `fail` | `unverified`, with a one-line reason and the evidence (file and line).
- Then `sdd-amber rebuild advance` runs all hard checks and writes the report `inbox/rebuild-report-<date>.md`:
  - every `Verify: test` rule has passing tests (`progress --verify`),
  - test fingerprint unchanged since the red phase of each area (`fingerprint --verify`); any change is an alarm,
  - protected test configuration unchanged,
  - API contract diff: the contract file vs. the API the new software actually exposes (`api-diff`),
  - golden files: example inputs produce the expected outputs (`golden`),
  - fixed requirements: each has a passing test or a `pass` verdict,
  - review items: the verifier's verdicts,
  - open "test doubt" items and blocked areas,
  - the open inbox items of the source if `inbox-override: yes`.
- **Result** (stored in the state and stated in the first line of the report):
  - `passed` — every item is checked and passes;
  - `passed-with-unverified` — nothing failed, but some items could not be checked mechanically (no adapter, YAML not readable, verdict `unverified`); the report lists them for the human to sign off;
  - `failed` — at least one item fails.
- If the result is `failed`, the step counts as a failed attempt: the orchestrator starts the implementer with the list of failures (repair), then advances again. After `rebuild.maxAttempts` the run stops with status `blocked`.
- The rebuild is **not finished** while any check fails, regardless of what the model claims. Phases 6 and 7 start only after `passed` or `passed-with-unverified`.

**Phase 6 — Review** (optional; the `review` skill's procedure with model `review`). *Gate:* a review report from this run exists in the inbox.

**Phase 7 — Documentation** (`amber-implementer`, model `implement`): generates `docs/` and the root `README.md` according to `layers/docs`; records assumptions made during the rebuild in `inbox/rebuild-assumptions-<date>.md` for `resolve` (the file is written even if there are none). *Gate:* `README.md` exists; the assumptions file exists; all tests still pass; fingerprints unchanged.

Throughout the run, `.amber/progress.json` shows phase, area, durations and the estimated remaining time (section 8.6.1).

**Done.** The CLI creates a `rebuild` audit event (source path and version, layer choices, models, verification result, link to the report), sets the status to `done`, removes `.amber/.lock-tests`, and keeps `rebuild-state.json`, `rebuild-progress.md` and `rebuild-verdicts.json` as a record (`sdd-amber rebuild clean` moves them to `inbox/archive/<date>/` when the user no longer needs them). The orchestrator's final summary states the verification result, points to the report, and tells the user to run `/sdd-amber:resolve` for the assumptions and findings.

The new project has its own `.amber/` (the copied blueprint plus the new `layers/tech` decisions), so it can be maintained and rebuilt again later.

#### 5.10.3 Old code

- `old-code: reference-only`: only the `amber-architect` agent may read files under the `source` path. The test writer and the implementer may not (this is how "never as a template" is enforced), and nobody may write there.
- `old-code: none`: no agent may read files under the `source` path.
- Both rules are enforced by the guard hook for the file tools (`Read`, `Grep`, `Glob`, `Write`, `Edit`) and on a best-effort basis for Bash commands that name the source path.

### 5.11 `architect` — compare architecture variants

Runs the architecture comparison of section 6.2.2: up to three variants are designed, checked by script, scored by a judge in two passes with swapped order, and the best one becomes a decision record.

- **Who starts it:** Claude, automatically, when a trigger of section 6.2.2 applies during normal development (path A or B); the user, with `/sdd-amber:architect <topic>`, whenever they want a comparison; and the rebuild, as part of phase 1 (section 5.10.2), which uses the same procedure through its own steps.
- **No questions.** The skill never asks the user anything. It ends with a summary: the winner, the scores of all variants, and the path of the decision record.
- **Procedure** (the CLI holds the state in `layers/tech/comparisons/A<nnnnn>/state.json`, so an interrupted run continues with `/sdd-amber:architect` or by the next trigger):
  1. `sdd-amber arch new --topic "<topic>" --areas <ids> [--rules <ids>]` allocates the next comparison ID and creates the folder with `brief.md` from the template. It prints the models to use (`models.architect`, `models.judge`).
  2. **Design** — one `amber-architect` agent (model `architect`) writes `brief.md` (the problem, the rules and fixed requirements in scope, the constraints, and 3–5 change scenarios) and then up to `architecture.maxVariants` variants `variant-a.json`, `variant-b.json`, `variant-c.json` in the format of section 6.2.2. It writes fewer variants when there are fewer genuinely different options; near-duplicates are not allowed. Only one viable variant → steps 4–6 are skipped and the decision records "no real alternative".
  3. **Measure** — `sdd-amber arch metrics A<nnnnn>` computes the structural metrics and the knock-out check (section 6.2.2) into `metrics.json`. A variant that fails the knock-out is excluded. If all variants fail, the designer gets one repair attempt with the list of uncovered rules; if they fail again, the comparison ends as `blocked` and an inbox item is written.
  4. **Judge, pass 1** — one `amber-judge` agent (model `judge`) receives `rubric.md`, `brief.md`, the surviving variants in the order a, b, c, and `metrics.json`. It writes `scores-1.json`.
  5. **Judge, pass 2** — a fresh `amber-judge` agent receives the same input with the variants in reverse order (c, b, a) and writes `scores-2.json`.
  6. **Score** — `sdd-amber arch score A<nnnnn>` validates both score files, computes the weighted result per variant and pass and the average, and decides (section 6.2.2). If the passes disagree, a third pass (`scores-3.json`) runs with the `architect` model, and the CLI decides again.
  7. **Record** — `sdd-amber arch record A<nnnnn>` writes `result.md`, creates the decision record in `layers/tech` (`Origin: ai`, or `Origin: user` if the user started the comparison and the winner matches their stated preference) with the winner, the scores, and the rejected variants under "Alternatives considered", and links the comparison folder. If the winner supersedes an existing `layers/tech` decision, the CLI sets the supersede links. Finally it creates the `architecture` audit event (section 3.14).
- **Token economy:** the judges never read code or the whole blueprint, only the files named above. Each variant file is limited to about 150 lines of content; the brief to about 100. The judge returns only the standard result block (section 9); details are in the score files.

### 5.12 `implement` — build the planned rules

`implement` is the explicit "now build it" command. It builds `planned` rules from start to finish **without asking the user anything**: all questions were settled by `resolve` (section 5.4).

- **Scope:** without arguments, all `planned` rules of ready features; `--area <id>` only that area; `--feature <E-id>` the rules of one feature (including its `feature-change` events); or a list of rule IDs.
- **Preconditions** (checked by `sdd-amber implement start`, which stops with a clear message if one fails): `validate` passes; the project commands are trusted; no rebuild is in progress; no unanswered question in `questions.md` concerns a rule in scope; every rule in scope belongs to a feature event whose readiness check passed (rules planned through path A are accepted, because Claude checked them in that conversation); a test command is configured. The CLI orders the areas by dependency (as in `rebuild-config`) and writes the run state to `.amber/.state/implement-state.json`.
- **Loop.** `skills/implement/SKILL.md` contains only the same kind of orchestrator loop as `rebuild` (section 5.10.1), driven by `sdd-amber implement next --json` and `sdd-amber implement advance`. For each area in scope:
  1. **red** — `amber-test-writer` (model `models.tests`) writes the tagged tests for the area's rules in scope. *Gate:* every rule in scope has a tagged test; none of these tests passes; no previously passing tagged test fails. The CLI then adds the new test files to `.amber/.lock-tests`.
  2. **green** — `amber-implementer` (model `models.implement`) writes the code. *Gate:* all tagged tests of the rules in scope pass; no regression; locked test files unchanged (fingerprint).
  3. **promote** — the CLI runs `rules promote` for the rules in scope; only rules with green tests become `implemented`.
  After all areas: **docs** — `amber-implementer` updates `docs/` according to `layers/docs`. *Gate:* tests still green. Then the CLI removes the test lock entries of this run and sets the run to `done`.
- **No questions during the run.** If an agent meets a point the rules do not settle, it chooses the reading that follows the rule text most literally, records it in `inbox/implement-assumption-<date>.md`, and continues. Each such assumption means the readiness check missed something; `status` counts them and `review` reports them, so the checklist can be improved.
- **Failures.** After `rebuild.maxAttempts` failed attempts in an area, the area is marked `blocked`, its rules stay `planned`, an inbox item explains why, and the run continues with the next area.
- **Progress.** The run's progress, phases, durations and an estimate of the remaining time are always readable from `.amber/progress.json` (section 8.6.1).
- **Running to the end.** While the run is `running`, the guard (section 6.5, policy D) lets only the named agent write, and the Stop hook keeps the loop going as long as it makes progress (section 6.3). If the session ends anyway, `/sdd-amber:implement` without arguments resumes the run from its state file.
- **End.** The summary lists the rules now `implemented`, blocked areas, assumptions written, and the features whose status changed (from the audit index).

Path A (a direct prompt for a small change, section 6.2) stays available; `implement` is the way for everything that went through the inbox.

---

## 6. Hooks and continuous operation

### 6.1 Installation scope and general hook rules

Plugins may be installed for the user (all projects) or per project. Therefore **every hook must be a no-op unless a blueprint exists** (section 3.0): exit immediately, silently, with code 0. Document this in `docs/user/configuration.md`.

Rules for all hooks:
- A hook **never calls a model, never uses the network, never performs a git write operation** and never writes outside `.amber/.state/` (exception: the lint hook runs the project's formatter, which changes the edited file).
- A hook **never breaks a session**: no blueprint, no Python, an unsupported format version, a malformed `amber.json`, or an internal error all lead to "do nothing" (exit code 0, or exit code 1 with a message on stderr for internal errors, which Claude Code treats as non-blocking). Hooks never exit with code 2; they block only through the JSON output described in section 0.1.
- Hooks normalize all paths (backslashes to forward slashes, case-insensitive comparison on Windows) before comparing them.
- Each hook behavior can be switched off per project in `amber.json` → `hooks` (section 3.11). `docs/user/troubleshooting.md` explains the switches.
- Time budgets (typical, on a normal laptop): without a blueprint under 50 ms (no Python start, section 4.4); `pre-tool` and `post-edit` without linting under 300 ms; `stop` and `session-start` under 1 s. The configured hook timeouts (section 6.7) are upper limits, not targets.

### 6.2 Feature workflow during normal development (enforced by `.amber/README.md` + hooks)

There are two ways to add a feature. Both end in the same build steps.

- **Path A — direct prompt** (small, clear features): the user asks for the feature in the conversation (e.g. "add a family discount"), and Claude runs steps 1–6 below without stopping. Anything unclear that comes up is decided by Claude as a reasonable assumption and recorded in the inbox (it is never asked mid-run).
- **Path B — inbox first** (larger features, or whenever the user wants the questions settled before anything is built): the user writes the wish into `.amber/inbox/requests.md` (or any other file in the inbox) and runs `/sdd-amber:resolve`. `resolve` derives the atomic requirements, asks questions in `questions.md` only where a question trigger applies (section 5.4), and writes the rules as `planned` — in the same round if no question was needed. Then the user runs `/sdd-amber:implement` (or `/sdd-amber:implement --feature E00002`), which builds steps 3–6 for exactly those rules from start to finish without questions (section 5.12). Step 2 is already done.

Build steps (Claude):
1. reads `overview.md`, routes to the area(s), reads only those specs,
2. writes the new rules into `spec.md` with status `planned` (and a decision record via `sdd-amber decision new` if a choice is involved; literal user instructions become fixed requirements), writes the `Rationale` entries for the new rules (section 3.3), and records the request with `sdd-amber audit new --kind feature` (section 3.14): a fresh summary (never the user's wording), the business reason if the prompt gives one, `Source: prompt`, the atomic requirements with their mapping to rules (section 3.14.1, derived before the rules are written), the decisions, the assumptions. A change to an earlier feature is recorded as `--kind feature-change --relates <E-id>`. Bug fixes and changes without rule changes get no event,
3. writes the tests (red), each tagged with its rule ID,
4. implements the code (green),
5. sets the rules to `implemented` by running `sdd-amber rules promote <rule-id …>` — the CLI runs the tests and changes the status only for rules whose tagged tests pass (section 8.4). The status is never set to `implemented` by editing the table by hand, except through `resolve` for already existing behavior (section 5.4),
6. updates docs per `layers/docs` if behavior changed.

For a change that does not alter behavior (refactoring, performance, internal cleanup), Claude changes no rule and ends its answer with the line `Blueprint unchanged: <reason>`.

For a bug fix: if the code violated an existing rule, no rule changes; a test tagged with the rule is added or corrected first. If the "bug" is really missing or wrong specification, the rule is added or replaced as in steps 2–5.

#### 6.2.1 When the full workflow applies (threshold)

The full workflow (rule `planned` → tests red → code green → `rules promote`) costs tokens and time. It applies only where it protects behavior:

| Change | Workflow |
|---|---|
| A rule or fixed requirement in `behavior/` is added, replaced or removed | **Full workflow.** |
| A bug fix where the code violates an existing rule | **Light:** one tagged test that reproduces the bug (red), then the fix (green). No rule change, no promote. |
| A layer rule is added or changed (design, copy, docs, operations, linting) | Rule in the layer's `spec.md`, decision record if a choice was made; **no red tests** (these rules use `Verify: review`). |
| A technology choice in `layers/tech` | Decision record; architecture comparison only if a trigger of section 6.2.2 applies; no red tests. |
| Refactoring, performance work without a rule, internal cleanup, renaming, dependency updates without behavior change, formatting, comments, tests-only changes, docs | **No workflow.** End the answer with `Blueprint unchanged: <reason>`. |

Rules for the full workflow:
- **Size of the red phase:** at least one tagged test per new or replaced rule; usually one to three. Tests cover the rule's stated examples and the obvious edge, not every combination. Additional tests are welcome, but are not required by the workflow.
- **Several rules at once:** write the tests for all new rules of the change together, run them once to prove red, then implement. Do not repeat the red proof per rule.
- **Doubt:** if it is unclear whether a change alters behavior, ask the litmus question of section 1.3 about the observable result. If the observable result changes, it is behavior.
- The Stop hook (section 6.3) follows the same threshold: it only reminds about areas whose source files were edited, and only about `planned` rules of those areas. Edits that touch no area (tests, docs, tooling) never trigger a reminder.

#### 6.2.2 Architecture changes: automatic comparison

Most changes fit the existing architecture and need no comparison. A comparison runs only when a change is hard to undo.

**Triggers.** Before writing rules or code (in path A after step 1; in path B when the user asks to build), Claude checks the change against `layers/tech`. If at least one trigger applies, Claude starts `/sdd-amber:architect` with the topic, and continues the feature with the winner's decision afterwards — without asking the user.

| ID | Trigger |
|---|---|
| T1 | The change would supersede or contradict a non-superseded decision in `layers/tech`. |
| T2 | The change adds a new external dependency of architectural weight: a framework, a database or other storage, a message broker, an external service, a new runtime or programming language. (A small utility library is not a trigger.) |
| T3 | The change touches the code of `architecture.areaSpread` (default 3) or more areas at once. |
| T4 | Persisted data (`data/`) or a contract (`api/`, `integrations/`) would change incompatibly with existing data or consumers. |
| T5 | The change introduces a new top-level module or layer of the software, or changes the communication between existing ones (for example synchronous calls replaced by events). |

**No comparison when:**
- the user prescribed the solution literally ("use PostgreSQL"). That is a decision with `Origin: user`, recorded with `sdd-amber decision new`, without variants, plus an `architecture` audit event with "prescribed by the user" as question and the user's words as reason;
- an `Origin: user` decision in `layers/tech` already settles the question (follow it);
- the same topic has a comparison of less than 30 days ago whose winner still applies.

`.amber/README.md` lists the triggers in the managed block (section 3.9), in one short table, so they are in every session.

**Variant format** (`variant-<x>.json`; one file per variant, language-independent, no code):

```json
{
  "id": "b",
  "title": "Events between fees and members",
  "summary": "Two to five sentences.",
  "components": [
    { "name": "FeeCalculator", "responsibility": "Computes yearly fees from member data.", "rules": ["fees-1", "fees-2", "fees-7"], "layer": "domain", "new": true }
  ],
  "interfaces": [
    { "name": "FeeQuery", "provider": "FeeCalculator", "kind": "call", "new": true }
  ],
  "dependencies": [
    { "from": "BillingExport", "to": "FeeCalculator", "via": "FeeQuery", "kind": "sync" }
  ],
  "layers": ["ui", "application", "domain", "infrastructure"],
  "externalDependencies": [ { "name": "PostgreSQL", "purpose": "storage", "new": true } ],
  "dataChanges": "None, or a description including migration of existing data.",
  "scenarios": [
    { "id": "S1", "touches": ["FeeCalculator"] }
  ],
  "testStrategy": "How components are tested in isolation.",
  "risks": ["One line each."]
}
```

- `layers` is ordered from top to bottom; a dependency may only point to the same or a lower layer. `kind` of a dependency: `sync` | `async` | `data` (shared storage).
- `scenarios` refers to the change scenarios of `brief.md` and lists the components each scenario would touch.

**Knock-out (K1, requirement coverage), checked by the CLI.** Every non-removed rule and fixed requirement in scope (listed in `brief.md`) must be assigned to at least one component, and no `Origin: user` decision of a layer set to *keep* or of `layers/tech` may be contradicted (the designer lists such constraints in the brief; the judge checks them). A variant with an uncovered rule is excluded before judging.

**Structural metrics, computed by the CLI** (`metrics.json`; facts the judge must use, not re-derive):
- number of components, interfaces and dependencies; dependencies per component (fan-in, fan-out); new components and new interfaces;
- dependency cycles (with the components involved); layer violations (dependencies pointing upward);
- per scenario: the number of touched components; the average over all scenarios;
- the ratio of components to rules in scope.

**Rubric** (`skills/architect/rubric.md`; scale 1–5 per criterion, anchors for 1, 3 and 5; the judge may use 2 and 4 between them):

| ID | Criterion | 1 | 3 | 5 | Default weight |
|---|---|---|---|---|---|
| K1 | Requirement coverage | — knock-out, not scored — | | | gate |
| K2 | Coupling | many direct, synchronous dependencies; components reach into each other's data | moderate dependencies, some shared data | few dependencies, through narrow interfaces | 15 |
| K3 | Cohesion | components mix unrelated responsibilities | mostly clear, a few mixed components | every component has one clear responsibility | 15 |
| K4 | Complexity | far more components, interfaces and connections than the rules in scope need | somewhat more than needed | the smallest structure that covers the rules cleanly | 15 |
| K5 | Dependency structure | cycles, or several layer violations | no cycles, one or two layer violations | no cycles, no layer violations | 10 |
| K6 | Change effort (scenarios) | typical scenarios touch many components | typical scenarios touch two or three components | typical scenarios touch one component | 20 |
| K7 | Testability | components can only be tested together or through the UI | most components testable in isolation | every component testable in isolation through its interfaces | 15 |
| K8 | Build effort (structural) | many new components and interfaces | a moderate number | few new components and interfaces | 10 |

- K5, K6 and K8 follow the CLI metrics directly; the judge may deviate by at most one point and must say why. K2, K3, K4 and K7 are judgments.
- **Evidence is mandatory:** each score has one or two sentences of evidence that name concrete components, interfaces or dependencies of the variant (for example "BillingExport calls FeeCalculator, MemberStore and BankClient directly"). `arch score` rejects a score file in which a cited name does not exist in the variant; the judge is re-run once.
- **Score file** (`scores-<n>.json`): `{ "pass": 1, "order": ["a","b","c"], "variants": { "a": { "K2": { "score": 4, "evidence": "…" }, … } } }`.

**Decision, computed by the CLI:**
- Per pass and variant: weighted score = Σ(weight × score) ÷ Σ(weights), on the scale 1–5. Final score = average of the passes.
- **Agreement:** the passes agree when they have the same winner. If they disagree, a third pass runs with the `architect` model and the order b, c, a (or b, a with two variants); the final score is then the average of all three passes.
- **Ties:** if the two best final scores differ by less than `architecture.tieMargin`, the CLI prefers, in this order: the variant without cycles and layer violations, the lower build effort (fewer new components and interfaces), the lower average scenario count. If still tied, variant `a`.
- The result (`result.md`) lists all scores per criterion and pass, the evidence, the metrics, whether the passes agreed, and the tie-break used.

**Which models** (defaults, configurable in `amber.json` → `models` and, for a rebuild, in `rebuild.md`):
- **Design: strong model** (`architect`, default `opus`). This is the step that decides the quality of the options; it runs once.
- **Judging: mid-tier model** (`judge`, default `sonnet`), two passes. The rubric, the CLI metrics and the evidence rule turn judging into a structured task, which a mid-tier model handles reliably. A model other than the designer also reduces the tendency of a model to prefer its own text.
- **Third pass only on disagreement: strong model.** The expensive model judges only when the cheap passes contradict each other.
- The comparison never reads code; its input is the brief and the variants. This keeps the cost of a comparison small compared with the feature it protects.

### 6.3 `Stop` hook — "did the blueprint keep up?"

Runs when Claude is about to finish a turn in the main conversation. It answers one question deterministically: *did Claude edit code of an area in this turn without touching that area's blueprint?*

It does **not** use git and does **not** run tests. It uses the **edit log** that the `PostToolUse` hook (section 6.4) keeps per session in `.amber/.state/edits-<session_id>.json`: the project-relative paths Claude edited since the Stop hook last evaluated. This makes the check precise (only Claude's own edits of this session count, not the user's manual changes or an already dirty working tree), fast, and independent of git.

Logic of `sdd-amber hook stop`, in this order:

1. No blueprint, `hooks.stopCheck` is `false`, or the format version is too new → allow the stop.
2. **A run is in progress** (a rebuild or an `implement` run with status `running`): the hook keeps the loop going as long as it makes progress. It compares the run's progress marker (step number plus number of ticked rules, stored by the CLI in the state file) with the marker it saw at its previous block (stored in `.amber/.state/stop-progress.json`).
   - Progress since the previous block, or no previous block in this turn → block with: *"A `<rebuild|implement>` run is in progress (step `<step>`). Continue the loop with `sdd-amber <rebuild|implement> next`. If you cannot continue, say exactly why and stop."* This also applies when `stop_hook_active` is `true`.
   - No progress since the previous block → allow the stop, set the run to `paused` with the reason "stopped without progress", and add nothing else.
   - Claude Code itself ends the turn after 8 consecutive Stop-hook blocks (section 0.1). The run state stays on disk; starting the skill again resumes it, and the `SessionStart` line says that a run is paused.
   For any other run status → continue with step 3. The blueprint check below is skipped while a run exists.
3. `stop_hook_active` is `true` in the hook input → allow the stop (prevents loops; outside a run each user turn gets at most one reminder).
4. The edit log is empty → allow.
5. `last_assistant_message` contains `Blueprint unchanged:` → clear the edit log, allow.
6. Map the logged paths to areas (`areaPaths`, or the folder-name fallback of section 3.11). Files matching `testPaths`, files under `docs/`, and files that belong to no area are ignored. An area is *covered* if the log contains a path under `.amber/behavior/<area>/`, or any path under `.amber/inbox/` (an open point was recorded).
7. Collect rules with status `planned` in areas whose source files or `spec.md` appear in the log. Also collect rules of those areas that no audit event mentions (rules without origin).
8. Clear the edit log. (The same edits never cause a second reminder.)
9. If there are areas with source edits that are not covered, or planned rules from step 7 → block with the feedback below; otherwise allow.

Feedback texts (combine the parts that apply):

- *"You changed code in `<areas>` but not the blueprint. Check whether `.amber/behavior/<area>/spec.md` or its decisions need an update. If behavior did not change (pure refactoring), end your answer with 'Blueprint unchanged: <reason>'."*
- *"These rules are still `planned`: `<rule IDs>`. If their tests are green, run `sdd-amber rules promote <rule IDs>`. If the feature is deliberately unfinished, say so."*
- *"These rules have no audit event: `<rule IDs>`. Record the request they came from with `sdd-amber audit new --kind feature` (summary and atomic requirements, not the user's wording)."*

Known limitation (document it): edits made through shell commands (`sed -i`, generators) are not in the edit log.

### 6.4 `PostToolUse` hook — edit log and linting on edit

Runs after `Write`, `Edit`, `MultiEdit` and `NotebookEdit` (`sdd-amber hook post-edit`).

**Edit log (always, if a blueprint exists).** Appends the edited file's project-relative path to `.amber/.state/edits-<session_id>.json`. Files outside the project root are ignored. Log files older than 7 days are deleted by the `SessionStart` hook.

**Inbox status (always, if a blueprint exists).** If the edited file lies under `.amber/inbox/`, regenerates `inbox/status.json` (section 3.8.1).

**Linting (only if `amber.json.lintOnEdit` is `true`, set by the `linting` preset, and the commands are trusted).**
- Applies to the edited file only, and only if it lies inside the project root, outside `.amber/`, and matches a `lintRules` entry.
- Runs the entry's `format` command, then its `lint` command, each with a 60-second limit, without a shell (section 3.11).
- If the linter reports problems (non-zero exit code): returns `{"decision": "block", "reason": "<linter output>"}` so Claude fixes them immediately. The output is cut to 4,000 characters, keeping the beginning.
- If the formatter changed the file, the feedback (or, without lint problems, an `additionalContext` note) says: "The file was reformatted; read it again before the next edit."
- **Loop protection:** a counter per file in `.amber/.state/` counts consecutive lint failures. From the fourth consecutive failure on the same file, the hook no longer blocks; it adds the note: "Linting still fails for `<file>`. Stop retrying, record the problem in `.amber/inbox/` and continue." A successful lint resets the counter.
- A missing tool (command not found) is reported once per session as a note, not as a lint failure.

### 6.5 `PreToolUse` hook — the guard

One hook (`sdd-amber hook pre-tool`) enforces every write and read restriction of the plugin. It is registered for `Write`, `Edit`, `MultiEdit`, `NotebookEdit`, `Read`, `Grep`, `Glob` and `Bash`. It denies with a `permissionDecisionReason` that says what is protected and what to do instead. It never returns `allow` (it never bypasses the user's permission settings); when it has no objection, it prints nothing.

"Write" below means the tools `Write`, `Edit`, `MultiEdit`, `NotebookEdit`. Policies are checked in this order; the first that denies wins.

**A. Script-owned files (always).** Writes are denied to: `.amber/.guard-canary`, `.amber/.state/**`, `.amber/rebuild-state.json`, `.amber/rebuild-progress.md`, `.amber/.lock-tests`, `.amber/inbox/status.json`, `.amber/status.json`, `.amber/progress.json`, `.amber/audit/**` (events are created only by the CLI and are immutable), and every `decisions/index.md`. Reason text names the CLI command to use instead (e.g. "generated file; run `sdd-amber index`").

**B. Test protection (if `.amber/.lock-tests` exists and `hooks.testGuard` is not `false`).**
- `.lock-tests` is a text file with one project-relative path or glob per line. **An empty file locks everything under `testPaths`.**
- Writes to locked files are denied.
- During a rebuild the CLI maintains the file (phase 2 appends the test files of each area). Outside a rebuild the user can lock all tests manually with `sdd-amber lock-tests on` and unlock with `sdd-amber lock-tests off`; `off` is refused while a rebuild is in progress.

**C. Plugin agents (if the hook input's `agent_type`, taken after the last `:`, starts with `amber-`).** Each agent may write only where its job requires:

| Agent | May write to | May not write to |
|---|---|---|
| `amber-extractor`, `amber-reviewer` | `.amber/inbox/**` | everything else |
| `amber-judge` | `.amber/layers/tech/comparisons/A*/scores-*.json` | everything else |
| `amber-verifier` | `.amber/inbox/**`, `.amber/rebuild-verdicts.json` | everything else |
| `amber-resolver`, `amber-architect` | `.amber/**` (except policy A) | everything outside `.amber/` |
| `amber-test-writer` | files under `testPaths`; `.amber/inbox/**` | everything else, including locked test files |
| `amber-implementer` | the project, `.amber/inbox/**` | `testPaths`, locked files, `rebuild.protectedPaths`, the rest of `.amber/` |

Git write operations in Bash commands are denied for all plugin agents.

**D. Run in progress (if `.amber/rebuild-state.json` or `.amber/.state/implement-state.json` exists with status `running`).**
- Writes by the main conversation, and by any agent that is not a plugin agent, are denied everywhere except `.amber/inbox/**`. Reason: "During a run only the agent named by `sdd-amber <rebuild|implement> next` writes files." (The user can pause the run with `sdd-amber rebuild pause` or `sdd-amber implement pause` to work manually.)
- The remaining items of this policy apply to a rebuild only.
- From the end of the skeleton step on, writes to `.amber/amber.json` and to `rebuild.protectedPaths` are denied for everyone.
- Old code (section 5.10.3): `Read`, `Grep` and `Glob` on paths under the `source` directory are denied for everyone except `amber-architect` when `old-code: reference-only`, and for everyone when `old-code: none`. Writes under `source` are always denied.
- Git write operations in Bash commands are denied for everyone.

**Bash commands (best effort).** Shell commands cannot be analysed completely. The guard denies a Bash command when (1) it contains a git write operation in a situation where those are denied, or (2) it names a path that the current policy protects against writing **and** contains a writing construct (`>`, `>>`, `tee`, `sed -i`, `rm`, `mv`, `cp`, `truncate`, `install`), or (3) it names the `source` path while reading it is denied. Everything the guard cannot see is caught afterwards by the fingerprint and hash checks of the rebuild gates. `docs/developer/hooks.md` states this limitation plainly.

The guard is used in rebuild phases 2–7 and for the plugin's agents at all times; the test lock can also be used manually.

### 6.6 `SessionStart` hook

If a blueprint exists and `hooks.sessionStart` is not `false`: prints **at most one line** (plain text on stdout, which Claude Code adds to the context), and nothing at all when there is nothing to report. The line contains only the parts that apply:

`sdd-amber: 3 open inbox items (2 unanswered questions) · 4 planned rules · blueprint format outdated, run /sdd-amber:migrate · project commands not trusted, run "sdd-amber trust" · rebuild in progress: 3 green (fees) · implement paused: run /sdd-amber:implement to resume`

It also deletes edit logs older than 7 days from `.amber/.state/` and regenerates `inbox/status.json` and `.amber/status.json`. Keep it to one line to save tokens.

### 6.7 `hooks/hooks.json`

```json
{
  "description": "sdd-amber: keeps the blueprint in step with the code and protects tests during a rebuild.",
  "hooks": {
    "SessionStart": [
      { "hooks": [ { "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber\" hook session-start", "timeout": 10 } ] }
    ],
    "PreToolUse": [
      { "matcher": "Write|Edit|MultiEdit|NotebookEdit|Read|Grep|Glob|Bash",
        "hooks": [ { "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber\" hook pre-tool", "timeout": 10 } ] }
    ],
    "PostToolUse": [
      { "matcher": "Write|Edit|MultiEdit|NotebookEdit",
        "hooks": [ { "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber\" hook post-edit", "timeout": 150 } ] }
    ],
    "Stop": [
      { "hooks": [ { "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber\" hook stop", "timeout": 10 } ] }
    ]
  }
}
```

- The commands use the shell form with the plugin path in double quotes, which works in `sh` and in Git Bash.
- The plugin registers exactly these four hooks. No hook is added to agent or skill frontmatter (plugin agents ignore `hooks` anyway).

---

## 7. Phases and lifecycle (must be explained in `docs/user/phases.md` with ASCII diagrams)

```
                  ┌───────────────────────────────────────────────┐
 NEW PROJECT      │ init → presets → (develop)                    │
                  └───────────────────────────────────────────────┘
                  ┌───────────────────────────────────────────────┐
 EXISTING PROJECT │ init → presets → extract → resolve → (develop)│
                  └───────────────────────────────────────────────┘
                  ┌───────────────────────────────────────────────┐
 DAILY            │ requests.md → resolve → implement             │
                  │ (or for small things: ask Claude directly)    │
 DEVELOPMENT      │   → spec (planned) → tests red → code green   │
                  │   → implemented     [Stop hook watches]       │
                  │   [big change? → architect: variants → judge] │
                  │ status (any time)   review (after features)   │
                  │ notes → inbox → resolve                       │
                  │ release (when shipping)                       │
                  └───────────────────────────────────────────────┘
                  ┌───────────────────────────────────────────────┐
 REBUILD          │ in the old project:                           │
                  │   resolve (inbox empty) → rebuild-config      │
                  │ in a new session in the target directory:     │
                  │   rebuild:                                    │
                  │   0 setup → 1 architecture → [pause?]         │
                  │   → 1 skeleton                                │
                  │   → per area: 2 tests red → 3 code green      │
                  │   → 4 refactor → 5 hard checks                │
                  │   → 6 review → 7 docs                         │
                  │   → resolve (assumptions & findings)          │
                  └───────────────────────────────────────────────┘
 MAINTENANCE: migrate (after plugin updates that change the format)
```

The user documentation must make it obvious **which skill to run when**, with a decision table like:

| Situation | Run |
|---|---|
| Starting a brand-new project | `/sdd-amber:init`, then `/sdd-amber:presets` |
| Adopting sdd-amber in an existing project | `/sdd-amber:init`, `/sdd-amber:presets`, `/sdd-amber:extract`, `/sdd-amber:resolve` |
| Adding a small, clear feature | just ask Claude normally |
| Adding a larger feature, with questions settled first | write the wish into `.amber/inbox/requests.md`, run `/sdd-amber:resolve` (answer `questions.md` and run it again if it asked anything), then `/sdd-amber:implement` |
| Want to change a rule or add a requirement deliberately | write it into `.amber/inbox/requests.md`, then `/sdd-amber:resolve` |
| "Where are we?" | `/sdd-amber:status` |
| Feature finished / before shipping | `/sdd-amber:review`, then `/sdd-amber:resolve` |
| Shipping a version | `/sdd-amber:release` |
| A big architectural change (runs automatically on triggers T1–T5) | `/sdd-amber:architect <topic>` |
| "What did I ask for, and is it done?" / "Why this architecture?" | `/sdd-amber:status`, or `sdd-amber audit status --open`; details in `.amber/audit/` |
| Plugin updated, warning about format | `/sdd-amber:migrate` |
| Rebuild with a better model | `/sdd-amber:resolve`, `/sdd-amber:rebuild-config`, then in the target directory `/sdd-amber:rebuild` |
| Rebuild was interrupted, paused or blocked | `/sdd-amber:rebuild` again in the target directory |

---

## 8. The CLI (deterministic helpers in `scripts/`)

All deterministic work is done by one program, `sdd-amber <subcommand>` (section 4.3 and 4.4). Rules for all subcommands:

- no network access, no git write operations (read-only git is used only by `inventory` and by `release` suggestions),
- human-readable output by default and a `--json` option (hook subcommands speak the hook protocol instead),
- clear exit codes (section 8.3),
- unit-tested in `tests/`,
- files are written atomically (write to a temporary file in the same directory, then rename), as UTF-8, keeping the line-ending style of an existing file,
- a subcommand that changes blueprint files prints the list of changed files.

### 8.1 Blueprint parsing and `validate`

A shared module parses `amber.json`, `overview.md`, `spec.md` rule tables, decision records, indexes, inbox headers and `rebuild.md`. `sdd-amber validate` reports **errors** (the blueprint is inconsistent) and **warnings**:

Errors:
- `amber.json` missing, not valid JSON, missing `formatVersion`, wrong value types, model names that are not an allowed alias;
- an area or layer folder without `spec.md` or `decisions/`; an area missing from `overview.md` or listed there without a folder; a layer folder not in `amber.json` → `layers` or the reverse; an ID that breaks the naming rules of section 3.1;
- rule table: missing columns, duplicate rule IDs, an ID that does not belong to the area, invalid status or `Verify` value, a `shortcut` rule without a `shortcut` decision, a `removed` rule without a decision, a `planned` rule with a `Since` value other than `—`;
- decisions: duplicate IDs, a file name that does not match the ID, missing header keys, invalid status, a decision referenced by a rule that does not exist, a supersede link that is not bidirectional, a supersede cycle;
- a golden `case.json` that is invalid or names missing files;
- audit: an event file that does not match its format, a duplicate event ID, an event that names a missing rule, decision, comparison or related event, an `architecture` comparison without an `architecture` event;
- an architecture comparison whose `result.md` names a winner that has no decision record, or a decision record that links a missing comparison;
- `questions.md`: duplicate question IDs, an ID higher than `counters.question`, a missing or invalid `Select`, options with invalid keys, `Select: text` with options.

Warnings:
- a stale `decisions/index.md` or generated README block (fixed by `sdd-amber index`);
- `.amber/README.md` above 150 lines; a `spec.md` above 300 lines;
- a non-removed rule that references a superseded decision;
- a missing `CLAUDE.md`/`AGENTS.md` reference block; a missing `.amber/.gitignore` or one without the `status.json`, `progress.json` or `inbox/status.json` entry;
- an answer in `questions.md` that does not match the answer grammar;
- a missing `inbox/requests.md`;
- a stale `audit/index.json` or `audit/index.md`; non-removed `behavior/` rules that no audit event mentions (rules without origin); non-removed rules without a `Rationale` entry; a `Rationale` entry that names an unknown rule;
- an inbox file with a malformed header.

### 8.2 Test results: precise and coarse mode

Several commands need to know whether the tests of a rule pass. Test frameworks differ, so the plugin relies on one widely supported report format.

- **Precise mode** (`testReport` is configured): the CLI runs `testCommand`, then reads the JUnit XML report. A test belongs to a rule if `testRuleTagPattern` matches its name (the `name` attribute, also tried against `classname` + `name`). A test is *passed* only if it has no `failure`, `error` or `skipped` element. A rule *passes* if at least one test is tagged with it and all its tagged tests passed. If the report file is missing or older than the start of the run, every test counts as *not passed*.
- **Coarse mode** (no `testReport`): the CLI scans the files under `testPaths` for rule tags (text match with `testRuleTagPattern`) and runs `testCommand`. If the command exits with 0, every rule with at least one tag passes; otherwise no rule passes. Coarse mode is acceptable for daily development; `status` says which mode is active and recommends configuring a report. **A rebuild always uses precise mode.**
- The tag scan (text match in test files) is also used to find rules without tests and tests with unknown rule IDs.
- `testCommand` runs with the project root as working directory, without a shell, with a time limit of 30 minutes, and only if the commands are trusted (section 3.11).

### 8.3 Check results and exit codes

Every check has one of three results. A check that could not be performed is never reported as passed.

| Result | Meaning | Exit code |
|---|---|---|
| pass | Checked, no problem. | 0 |
| fail | Checked, at least one problem (also: validation errors). | 1 |
| unverified | Nothing failed, but at least one item could not be checked (no adapter configured, YAML not readable, command not trusted). | 3 |

Exit code 2 means the command could not run at all (wrong arguments, no blueprint, no Python version). Hook subcommands follow section 6.1 instead.

### 8.4 Subcommands

Names in parentheses are the script names used in revision 1 of this document.

**General**
- `preflight --skill <name>` — the start check of every skill (section 5.0).
- `init-blueprint` — creates `.amber/` from the templates; never overwrites an existing file; `--repair` adds missing standard files only.
- `area add <name>`, `layer add <name>` — create the folder with the standard files, register it (`overview.md` row with placeholders, or `amber.json` → `layers`), run `index`.
- `detect` — detects languages, test command, test paths, JUnit report options and lint tools from project files.
- `trust` — prints the project commands of `amber.json` and stores their hash (section 3.11). `--check` only reports.
- `validate` — blueprint consistency check (section 8.1).
- `index` — regenerates every `decisions/index.md`, `audit/index.json`, `audit/index.md` and the generated block of `.amber/README.md`.

**Machine interface** (section 8.6)
- `get <ref>` — resolves any reference and prints the parsed entry.
- `export` — prints the whole blueprint as one JSON document.
- `status --write` — rewrites `.amber/status.json` only.

**Audit**
- `audit new --kind feature|feature-change|baseline|architecture --title "<title>" --rules <ids> [--areas <ids>] [--decisions <ids>] [--relates <E-ids>] [--source prompt|inbox:<path>|extract] [--source-file <path>[,<path>…]] --summary "<text>" [--reason "<text>" --reason-basis stated|derived|not-stated] [--requirements-file <path>] [--readiness-file <path>] [--assumptions-file <path>]` — allocates the next event ID, reads the atomic requirements from a JSON file (`[{ "text", "reason": "<text>" | null, "from": { "source": <index>, "lines": [n…] } | null, "type": "rule|fixed|layer:<id>|out-of-scope", "rules": [...], "covered": [...] }]`), assigns the requirement IDs, freezes the current rule texts, writes the event atomically and regenerates the audit index. The source files (inbox notes; for a prompt the model writes it to `.amber/.state/audit-draft-source.md`, which is deleted afterwards) are used **only for checks and line references, never copied**. It refuses unknown rule or decision IDs, line numbers that do not exist in the source, a requirement without rules (unless out of scope), a new rule that no requirement maps to, a `feature-change` without `--relates`, and any summary or requirement that reuses the user's wording (section 3.14.1, rule 3). `--print-lines` prints the numbered source to the terminal, so the model can refer to line numbers.
- `audit show <E-id>` — prints the event and its computed status.
- `audit status [--feature <E-id>] [--open]` — prints features with their computed status (`--open`: only those not done) and the architecture decisions. With `--json` it prints the `audit/index.json` document computed live.
- `status` — section 5.5.

**Rules and decisions**
- `decision new --area <area-or-layer> --title "<title>" [--origin user|ai] [--status accepted|shortcut|rejected] [--supersedes D…] [--rules id,…]` — allocates the next ID, creates the record from the template with today's date and `Version: unreleased`, updates the `Status:` line of superseded records, regenerates the index, prints the file path. The model then fills in Context, Decision, Consequences and Alternatives.
- `decision show <id>` — prints the path and the content of a record.
- `decision renumber <old-id>` — gives an unreleased record the next free ID and updates all references (section 3.4).
- `rules promote <rule-id …> | --area <area> | --all-planned [--reviewed]` — runs the tests (section 8.2) and sets every given `planned` rule that passes to `implemented` with `Since: unreleased`. Rules that do not pass stay `planned` and are listed with the reason (no tagged test, failing test). `Verify: review` rules are promoted only with `--reviewed`.

**Inbox**
- `inbox status [--write]` — lists the inbox files with header data, grouped by area, and counts answered, unanswered and invalid questions. With `--json` it prints the document of section 3.8.1 (computed live) and also rewrites `inbox/status.json`; `--write` only rewrites the file. Exit codes (an exception to section 8.3, so that scripts can branch on them): `0` the inbox is empty or idle, `10` the user has to answer questions (`needs-user`), `11` `resolve` should run (`needs-resolve`), `2` the command could not run.
- `inbox answer <question-id> (--select <key>[,<key>…] | --none | --text "<text>" | --other "<text>" | --skip | --drop | --clear)` — validates the answer against the question's `Select` kind and options, writes the `Answer:` line in `questions.md` atomically, and regenerates `status.json`. Several questions can be answered in one call by repeating the group (`Q7 --select a Q8 --select a,c`). `--json` prints the updated question objects. Unknown IDs or invalid answers change nothing and exit with `1`.
- `inbox add (--text "<text>" | --file <path>) [--kind note|feature] [--areas <ids>] [--source <name>]` — creates an inbox note from outside (section 8.6).
- `inbox number` — assigns IDs to new `Q?` questions from `counters.question` (section 3.8).
- `inbox take-requests` — moves the content of a pending `requests.md` into `request-<date>-<n>.md` and resets `requests.md` to the template (section 3.8); does nothing when it is blank; recreates it when it is missing.
- `inbox archive [<file> …] [--answered-questions]` — moves files to `inbox/archive/<date>/`; removes answered questions from `questions.md` (moving them to the archive).

**Extract**
- `inventory` — repository inventory and chunk plan for `extract` (section 5.3); `--summary` prints only languages, size and top-level structure; `--mark <chunk-id> <status>` updates the plan.
- `history-extract` — extracts only the user's own messages from the Claude Code session files of the current project into `.amber/.state/history/` (section 5.3). Because the transcript format is not documented, it works defensively:
  - the session folder is `<config-dir>/projects/<name>`, where `<config-dir>` is `CLAUDE_CONFIG_DIR` or `~/.claude`, and `<name>` is the absolute project path with every character that is not a letter or digit replaced by `-`. If that folder does not exist, it searches the other folders for transcripts whose records name the project path as working directory;
  - it reads the files line by line (never loading a whole file), keeps only records that are user messages typed by the human (text content only), and skips tool results, subagent conversations, and injected or generated content (system reminders, command output, hook messages);
  - every kept message is stored with its session date; long messages are cut to 4,000 characters;
  - records it cannot interpret are skipped and counted; if nothing can be interpreted, it reports that the format is unknown (exit code 3) and `extract` continues without this source.

**Presets**
- `presets list` — lists presets from the three sources with shadowing (section 5.2).
- `presets install <name>` — performs the file part of an installation; `--dry-run` prints what would happen.

**Release and migration**
- `changelog` — collects the unreleased changes; `--apply <version>` writes the version into rules, decisions and `amber.json` (section 5.7).
- `migrate` — format migrations with backup; `--dry-run` (section 5.8).

**Checks**
- `progress` — generates, updates and verifies `rebuild-progress.md` (ticks only on passing tagged tests); `--verify` fails if any `test` item is unticked.
- `fingerprint` — stores (`--store <area>`) and verifies (`--verify`) SHA-256 hashes of test files and protected files. Verification reports changed, deleted and — for locked globs — added files.
- `api-diff` — compares the contract (`behavior/api/openapi.json` or `.yaml`) with the document printed by `apiExportCommand`.
  - Compared: paths, methods, parameters (name, location, required), request body and response status codes, and the schemas' property names, types and required lists, after resolving local `$ref`s.
  - Missing or changed elements are failures. Additional paths, methods or optional properties in the implementation are reported as warnings, not failures.
  - *Unverified* when no `apiExportCommand` is configured, when no contract file exists while `api/` has rules mentioning REST, or when a YAML file cannot be read (section 4.3).
  - Limitations (document them): no semantic comparison of descriptions, examples, security schemes or remote references.
- `golden` — runs every golden case: calls `goldenCommand` with `{case}` and `{actual}` replaced, then compares the actual output with the expected file using the case's `compare` mode. A case whose adapter exits with a non-zero code fails. Without `goldenCommand`, all cases are *unverified*.
- `lock-tests on|off` — creates (empty) or removes `.amber/.lock-tests` for manual test protection (section 6.5).

**Architecture**
- `arch new --topic "<topic>" --areas <ids> [--rules <ids>]` — allocates the next comparison ID `A<nnnnn>` (scanning `layers/tech/comparisons/`), creates the folder with `brief.md` and `state.json`, prints the models to use.
- `arch metrics <id>` — validates the variant files, runs the knock-out check and writes `metrics.json` (section 6.2.2).
- `arch score <id>` — validates the score files (including cited names), computes weighted scores, agreement and tie-breaks; prints whether a third pass is needed.
- `arch record <id>` — writes `result.md`, creates the decision record and sets supersede links.
- `arch status [<id>]` — prints the state of one or all comparisons.

**Implement**
- `implement start [--area <id>] [--feature <E-id>] [<rule-id> …]` — checks the preconditions of section 5.12, orders the areas, creates the run state; resumes an existing paused run when called without arguments.
- `implement next` / `implement advance` — like the rebuild loop (section 5.10.1), with the steps red, green, promote per area and a final docs step.
- `implement status`, `implement pause`, `implement resume`, `implement abort` — `abort` ends the run, removes this run's test lock entries and leaves all rules as they are.

**Rebuild**
- `rebuild config [--from <file.json>]` — prints `rebuild.md` as JSON, or writes it from JSON (section 5.9).
- `rebuild scaffold` — creates the rebuild target from `rebuild.md` (section 5.9).
- `rebuild next` — prints the current step and what to do (section 5.10.1); creates the state on the first call.
- `rebuild advance` — runs the gate of the current step and moves the state (section 5.10.2).
- `rebuild status` — prints the state and the progress counts.
- `rebuild pause` / `rebuild resume` — sets the status to `paused` / back to `running`.
- `rebuild clean` — archives the rebuild runtime files of a finished rebuild.

**Hooks** (section 6)
- `hook session-start` — SessionStart line.
- `hook pre-tool` — the guard (`test-guard`).
- `hook post-edit` — edit log and linting (`lint-on-edit`).
- `hook stop` — the Stop check (`stop-check`).

The model configuration of revision 1's `apply-models` script is part of `rebuild next` (section 8.5).

### 8.5 Model selection (central, not hardcoded)

- **Single source of truth:** for a rebuild it is `.amber/rebuild.md` (section `## Models`); for the other skills it is `amber.json` → `models` (`extract`, `resolve`, `review`).
- **Mechanism:** the skills pass the configured alias as the `model` parameter of the Agent tool call when they start a plugin agent. In a rebuild the alias comes from the output of `sdd-amber rebuild next`; in other skills from the output of `sdd-amber preflight`. No model name appears in any skill or agent file.
- The value `inherit` means: pass no `model` parameter; the agent then uses the model of the session.
- The plugin's own agent files use `model: inherit`.
- Allowed values are the aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit` (the per-invocation parameter accepts aliases only). `validate` rejects anything else. When Claude Code adds or removes aliases, only the list in the CLI changes.
- The plugin never creates or modifies agent files in the project and never modifies files inside the installed plugin directory.
- `docs/user/configuration.md` explains that an organization's model restrictions (`availableModels`) or the environment variables `CLAUDE_CODE_SUBAGENT_MODEL` / `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` can override the configured models, and gives cost guidance: cheap model for extraction, strong model for architecture and review.

### 8.6 Machine interface (control from other systems)

Everything a person can do with the plugin can also be done by another system (a dashboard, a ticket system, a CI job, a bot), and everything the plugin knows can be read as JSON. The Markdown files stay the place where people read and write; JSON is the stable interface for programs.

**Four ways in:**

| Purpose | How |
|---|---|
| **Read** state without running anything | Generated JSON files: `.amber/status.json` (project overview), `.amber/inbox/status.json` (inbox and questions, section 3.8.1), `.amber/audit/index.json` (features, requirements, architecture decisions, section 3.14). |
| **Read** live and in detail | `sdd-amber <subcommand> --json`, in particular `status`, `get <ref>`, `export`, `inbox status`, `audit status`, `implement status`, `rebuild status`, `arch status`, `validate`. |
| **Act** deterministically | CLI subcommands without a model: `inbox add`, `inbox answer`, `inbox take-requests`, `implement pause\|resume\|abort`, `rebuild pause\|resume`, `rebuild config --from`, `lock-tests`, `trust`, `index`, `validate`. |
| **Act** with a model | Start a skill headless: `claude -p "/sdd-amber:<skill> [args]"` in the project directory (verify V8), with `--answers <file>` where the skill would ask. The skill's result is then read from `.amber/.state/last-run/<skill>.json`. |

**`.amber/status.json` (project overview).** Generated, never committed, written atomically by every CLI subcommand that changes the blueprint, by every skill at its end, and by the `SessionStart` and `Stop` hooks. It contains no details, only counts, states and links to the detailed documents:

```json
{
  "schema": "sdd-amber/status",
  "schemaVersion": 1,
  "pluginVersion": "0.1.0",
  "generatedAt": "2026-12-21T09:03:00+01:00",
  "blueprint": { "root": "/home/me/work/club-manager", "formatVersion": 1, "projectVersion": "1.2.0", "valid": true, "trusted": true },
  "nextAction": { "who": "user", "what": "answer-questions", "command": "/sdd-amber:resolve", "ref": "file:.amber/inbox/questions.md" },
  "inbox": { "state": "needs-user", "questionsUnanswered": 2, "details": "file:.amber/inbox/status.json" },
  "rules": { "planned": 3, "implemented": 41, "shortcut": 2, "removed": 5, "withoutTest": 1, "withoutRationale": 4 },
  "features": { "done": 6, "partial": 1, "planned": 1, "dropped": 0, "details": "file:.amber/audit/index.json" },
  "runs": [
    { "kind": "implement", "state": "paused", "step": "green", "area": "area:fees", "progress": { "done": 2, "total": 3 }, "reason": "stopped without progress", "details": "file:.amber/progress.json" }
  ],
  "lastRuns": { "resolve": { "at": "2026-12-21T08:58:00+01:00", "result": "ok", "details": "file:.amber/.state/last-run/resolve.json" } }
}
```

`nextAction.what` is one of: `none`, `answer-questions`, `run-resolve`, `run-implement`, `resume-run`, `fix-blocked`, `run-migrate`, `update-plugin`, `trust-commands`, `fix-validation`. A controlling system can loop on this one field.

**One reference format everywhere.** All JSON documents, and all CLI input that names an entry, use the same reference strings. In Markdown files the plain IDs are used (`fees-7`, `D00003`, …), because every ID pattern is unambiguous:

| Kind | Reference | ID pattern | Unique within |
|---|---|---|---|
| area / layer | `area:fees`, `layer:tech` | `[a-z][a-z0-9]*(-[a-z0-9]+)*` | blueprint |
| rule / fixed requirement | `rule:fees-7`, `rule:fees-F1` | `<area-or-layer>-F?<n>` | blueprint |
| rationale entry | `rationale:fees-7` (the entry covering that rule) | — | blueprint |
| decision | `decision:D00003` | `D\d{5,}` | blueprint |
| audit event | `event:E00002` | `E\d{5,}` | blueprint |
| requirement | `req:E00002.R1` | `E\d{5,}\.R\d+` | blueprint |
| question | `question:Q7` | `Q\d+` | blueprint lifetime |
| comparison | `comparison:A00001` | `A\d{5,}` | blueprint |
| finding | `finding:extract-fees-02.md#F-fees-02-014` | `F-[a-z0-9-]+-\d+` | its inbox file |
| golden case | `golden:fees/bank-export-basic` | `<area>/<case>` | blueprint |
| file | `file:.amber/behavior/fees/spec.md` (optionally `#<anchor>` or `:<line>`) | path relative to the blueprint root, forward slashes | — |

- Wherever a JSON document points to something, it uses a **reference object**: `{ "ref": "rule:fees-7", "path": ".amber/behavior/fees/spec.md", "line": 23, "anchor": "fees-7" }`. `ref` is always present; `path`, `line` and `anchor` are added where known. `line` is informative (it changes when files are edited); `ref` is the stable key. Shorthand fields that hold only a reference string (like `"details"` above) use the same strings.
- `sdd-amber get <ref> --json` resolves any reference and returns `{ "ref", "path", "line", "anchor", "kind", "data" }`, where `data` is the parsed entry (a rule with status, since, verify, decisions, rationale and requirements; a decision with all header fields and sections; an event; a question with options and answer; …). An unknown reference exits with `1`.
- `sdd-amber export --json` prints the whole blueprint as one document: areas, layers, rules with rationale, decisions, events, requirements, questions, comparisons, and all reference links in both directions. It is the bulk interface for systems that mirror the blueprint.

**Consistent JSON.** All JSON the plugin writes or prints:
- starts with `schema` (`sdd-amber/<name>`) and `schemaVersion`; within a `schemaVersion` fields are only added, never removed or renamed;
- has a JSON Schema in `templates/schemas/<name>.schema.json` (status, inbox-status, audit-index, export, get, rebuild-config, rebuild-state, implement-state, progress, last-run, log-entry, variant, metrics, scores, and the `--answers` schema of every skill); `docs/integration/schemas.md` lists them;
- uses camelCase keys, ISO 8601 timestamps with offset, paths relative to the blueprint root with forward slashes, `null` for "not known", and the enum values written in this document;
- is UTF-8 with two-space indentation, keys in a fixed order; documents that are committed (`audit/index.json`) contain no timestamps, so they only change when their content changes.

**Markdown formats are fixed.** Every Markdown file the CLI parses (specs, decisions, events, questions, inbox headers, findings, `rebuild.md`, `overview.md`) has exactly the structure given in this document: headings, header keys and table columns in the given order. `validate` reports deviations. When a format changes, `formatVersion` increases and `migrate` converts it (section 3.13), so programs that read the JSON views are not affected by Markdown changes.

**Writing from outside.**
- `sdd-amber inbox add (--text "<text>" | --file <path>) [--kind note|feature] [--areas <ids>] [--source <name>]` — creates a new inbox note with a correct header (`source` is the name of the calling system, default `external`), so a ticket system can hand over a wish without editing `requests.md`. Returns the note's reference.
- `sdd-amber inbox answer` (section 8.4) answers questions, including multi-select.
- Rules, decisions and events are never written from outside directly; they come from `resolve`, `implement` and the other skills, so the readiness check, the audit and the validation always run.

**Run state files.** `.amber/rebuild-state.json` and `.amber/.state/implement-state.json` have fixed schemas: `schema`, `schemaVersion`, `kind`, `state` (`running` | `paused` | `blocked` | `done` | `aborted`), `reason`, `step`, `area`, `attempt`, `startedAt`, `updatedAt`, `scope` (references), `progress` (`done`, `total`, per area), `blocked` (references with reasons), `assumptions` (references to inbox files).

#### 8.6.1 `.amber/progress.json` (progress of a build run)

Shows another system, at any moment, where an `implement` run or a rebuild stands: which phase is running, which are done, how long each took, how much is left, and an estimate of the remaining time. Before the first run the file does not exist; after a run ends it keeps the final state until the next run starts. One schema serves both kinds of run, so a reader needs no special cases.

**Who writes it, and when.** Only the CLI, atomically, at every state change of a run: `implement start`/`rebuild next` on the first call, every `next` (a step starts), every `advance` (a step ends, passes or fails), `pause`, `resume`, `abort`, and the Stop hook when it pauses a run. Between two writes nothing changes; `updatedAt` tells a reader how fresh the file is. The file is a view: the run state files (`implement-state.json`, `rebuild-state.json`) remain the source the CLI works from.

**Phases.** Every step of a run belongs to a phase with a fixed ID. The list of phase IDs is fixed and the same in every project:

| Phase ID | Used by | Meaning |
|---|---|---|
| `setup` | implement, rebuild | preconditions, run state, progress list, guard self-test |
| `arch-variants` | rebuild (and implement only if `resolve` left a comparison open) | designing architecture variants |
| `arch-judge` | rebuild | judging passes 1–3 |
| `architecture` | rebuild | elaborating the winning variant |
| `pause` | rebuild | waiting for the user after architecture |
| `skeleton` | rebuild | project skeleton |
| `red` | implement, rebuild | writing tests and proving them red (per area) |
| `green` | implement, rebuild | implementing until green (per area) |
| `promote` | implement | setting rules to `implemented` (per area) |
| `refactor` | rebuild | cleaning up |
| `verify` | rebuild | hard checks and verifier |
| `review` | rebuild | optional review |
| `docs` | implement, rebuild | documentation |
| `done` | implement, rebuild | final state |

Phases a run does not use are listed with `state: "skipped"`, so the list always has the same shape for one kind of run.

**Format:**

```json
{
  "schema": "sdd-amber/progress",
  "schemaVersion": 1,
  "run": {
    "id": "implement-2026-12-21T09-20-00",
    "kind": "implement",
    "scope": [ { "ref": "event:E00002" } ],
    "state": "running",
    "reason": null,
    "startedAt": "2026-12-21T09:20:00+01:00",
    "updatedAt": "2026-12-21T09:41:12+01:00",
    "endedAt": null,
    "elapsedSeconds": 1272
  },
  "current": {
    "phase": "green",
    "area": { "ref": "area:fees" },
    "step": 5,
    "attempt": 2,
    "agent": "amber-implementer",
    "model": "sonnet",
    "startedAt": "2026-12-21T09:35:40+01:00"
  },
  "percent": { "steps": 55, "rules": 33 },
  "counts": {
    "steps": { "done": 5, "total": 9 },
    "rules": { "done": 1, "total": 3, "blocked": 0 },
    "areas": { "done": 1, "total": 2, "blocked": 0 },
    "attemptsFailed": 1,
    "assumptions": 0
  },
  "phases": [
    { "id": "setup", "state": "done", "startedAt": "2026-12-21T09:20:00+01:00", "endedAt": "2026-12-21T09:20:04+01:00", "durationSeconds": 4 },
    { "id": "red", "state": "running", "areas": [
        { "area": { "ref": "area:members" }, "state": "done", "durationSeconds": 310 },
        { "area": { "ref": "area:fees" }, "state": "done", "durationSeconds": 402 } ] },
    { "id": "green", "state": "running", "areas": [
        { "area": { "ref": "area:members" }, "state": "done", "durationSeconds": 488 },
        { "area": { "ref": "area:fees" }, "state": "running", "attempt": 2 } ] },
    { "id": "promote", "state": "running", "areas": [
        { "area": { "ref": "area:members" }, "state": "done", "durationSeconds": 21 },
        { "area": { "ref": "area:fees" }, "state": "pending" } ] },
    { "id": "docs", "state": "pending" },
    { "id": "done", "state": "pending" }
  ],
  "steps": [
    { "n": 1, "phase": "setup", "area": null, "state": "done", "attempts": 1, "startedAt": "…", "endedAt": "…", "durationSeconds": 4 },
    { "n": 5, "phase": "green", "area": { "ref": "area:fees" }, "state": "running", "attempts": 2, "startedAt": "…", "endedAt": null, "durationSeconds": null,
      "lastFailure": "2 tagged tests still fail: rule:fees-7, rule:fees-8" }
  ],
  "rules": [
    { "ref": "rule:members-4", "area": "area:members", "state": "done" },
    { "ref": "rule:fees-7", "area": "area:fees", "state": "red" },
    { "ref": "rule:fees-8", "area": "area:fees", "state": "red" }
  ],
  "estimate": {
    "remainingSeconds": 1150,
    "finishAt": "2026-12-21T10:00:20+01:00",
    "method": "median-step-duration",
    "basis": "4 finished steps of this run, 3 earlier runs",
    "confidence": "low"
  }
}
```

**Rules for the content:**
- `run.state`: `running` | `paused` | `blocked` | `done` | `aborted`; `run.reason` explains `paused`, `blocked` and `aborted`. Phase, area and step states: `pending` | `running` | `done` | `failed` (an attempt failed, a retry follows) | `blocked` | `skipped`. Rule states: `planned` | `red` (test written and proven red) | `done` (green and promoted) | `blocked`.
- `steps` lists every step of the run in order, created when the run starts (pending steps have `null` times), so the total is known from the beginning and `counts.steps.total` does not change during a run, except when a repair attempt adds a step in the rebuild's `verify` phase (then `total` grows and the step says `"repair": true`).
- `percent.steps` = finished steps ÷ all steps; `percent.rules` = rules `done` ÷ rules in scope. Both are integers 0–100. A blocked step or rule counts as finished for `steps`, not for `rules`.
- **Durations** are measured by the CLI between `next` (start) and `advance` (end) of a step, in whole seconds; waiting time in `paused` is not counted in step durations, but is part of `elapsedSeconds`.
- **Estimate:** remaining steps × the median duration of finished steps of the same phase in this run; for phases without a finished step in this run, the median of that phase from earlier runs of the project (kept in `.amber/.state/progress-history.jsonl`, one line per finished step: kind, phase, duration, number of rules); without any basis, `estimate` is `null`. `confidence` is `low` (fewer than 3 finished steps of the relevant phases), `medium` (3–9) or `high` (10 or more). An estimate is never shown as a promise; the documentation says so.
- **Staleness:** a reader can tell that a run has stopped when `run.state` is `running` but `updatedAt` is older than the longest step duration of the run plus 15 minutes. `sdd-amber implement status` (or `rebuild status`) reports this as `stalled: true`; the file itself never guesses.
- Large scopes: `steps` and `rules` are complete lists; for more than 2,000 rules, `rules` is omitted and only `counts.rules` is written (the field `"rulesOmitted": true` says so); `sdd-amber implement status --json --rules` prints the full list.
- `.amber/status.json` → `runs[]` links to this file; the `SessionStart` line shows `implement 55% (green, fees)` while a run exists.

**Last-run results.** Every skill writes `.amber/.state/last-run/<skill>.json` at its end: `schema`, `schemaVersion`, `skill`, `startedAt`, `endedAt`, `result` (`ok` | `partial` | `blocked` | `stopped`), `summary` (the text summary), `changed` (references of everything created or changed), `questionsAsked` (references), `nextAction` (as in `status.json`).

**Change log for integrations.** Every CLI subcommand that changes the blueprint appends one line to `.amber/.state/log.jsonl`: `{ "at", "command", "skill", "changed": [refs], "result" }`. A system that wants to react to changes reads new lines from it (the file is rotated at 5 MB; old parts get a numeric suffix). It is local runtime data, not an audit: the audit trail of section 3.14 remains the record of what was decided.

**Exit codes** are the same everywhere (section 8.3; `inbox status` additionally `10`/`11`). With `--json`, a command that fails still prints a JSON document: `{ "schema": "sdd-amber/error", "schemaVersion": 1, "error": { "code", "message", "ref" } }`.

---

## 9. Subagents (`agents/`)

| Agent | `tools` | Default model (from configuration) | Purpose |
|---|---|---|---|
| `amber-extractor` | Read, Grep, Glob, Write | cheap (`models.extract`, default `haiku`) | analyze one chunk for `extract`, write findings to the inbox |
| `amber-resolver` | Read, Grep, Glob, Write, Edit, Bash | `models.resolve`, default `sonnet` | `resolve`: turn inbox items into questions; apply answers to specs and decisions |
| `amber-architect` | Read, Grep, Glob, Write, Edit, Bash, WebSearch, WebFetch | strong (rebuild `architect`, e.g. `opus`) | rebuild phase 1 |
| `amber-test-writer` | Read, Grep, Glob, Write, Edit, Bash | rebuild `tests` or `models.tests`, e.g. `sonnet` | rebuild phase 2; `implement` red step |
| `amber-implementer` | Read, Grep, Glob, Write, Edit, Bash | rebuild `implement` or `models.implement`, e.g. `sonnet` | rebuild skeleton, phases 3–4, repair, phase 7; `implement` green and docs steps |
| `amber-verifier` | Read, Grep, Glob, Write, Bash | rebuild `verify`, e.g. `sonnet` | rebuild phase 5 (non-scriptable checks) |
| `amber-reviewer` | Read, Grep, Glob, Write, Bash | strong (`models.review`, default `opus`), ideally different from the implementer | `review` |
| `amber-judge` | Read, Write | mid-tier (`models.judge` or rebuild `judge`, default `sonnet`); the third pass uses the `architect` model | scores architecture variants with the rubric (section 6.2.2) |

Rules for all agents:

- Frontmatter: `name`, `description`, `tools`, `model: inherit`, and `maxTurns` as a cost limit (suggestion: extractor 40, others 150). No other fields.
- **Where an agent may write is enforced by the guard hook** (section 6.5, policy C), not by the `tools` list, because the `tools` list cannot restrict paths. "Read-only" agents (extractor, reviewer, verifier) have `Write` only so they can put their report into the inbox; the guard denies every other target. Agents with `Bash` can technically change files through shell commands; the prompt forbids it, the guard blocks the detectable cases, and the rebuild's fingerprints detect the rest.
- Each agent prompt states: its single responsibility; what it may read; what it may write; where its output goes (usually the inbox); the litmus test; that it must never perform git write operations; that it cannot ask the user and must write open points to the inbox instead; and the result format below.
- The rulebook (`.amber/README.md`) reaches agents through the project's `CLAUDE.md` import. Agent prompts therefore do not repeat it; they only add what is specific to the agent.
- **Result format.** Every agent ends with at most 15 lines:

  ```
  RESULT: ok | partial | blocked
  Files written: <paths>
  Counts: <e.g. 14 findings (9 intended, 3 unclear, 2 suspicious)>
  Open points: <one line each, or "none">
  ```

  The agent never returns file contents or long explanations; details belong in the files it wrote.
- Agent prompts are short (under 150 lines each). Long checklists (for example the review checklist) live in files next to the skill that uses them and are named in the task the skill gives the agent.

---

## 10. Quality requirements for the plugin itself

- **Tests** for the whole CLI and all hooks, written with Python's `unittest` and run by `python tests/run.py`, which also writes a JUnit XML report (so the plugin's own blueprint runs in precise mode). The tests must include at least:
  - Stop hook: loop prevention through `stop_hook_active`; no reminder twice for the same edits; `Blueprint unchanged:` accepted; no-op without a blueprint; behavior during a rebuild;
  - every hook: no-op without `.amber/`, without Python (launcher test), with a too-new format version and with a broken `amber.json`; never exit code 2;
  - guard: every policy of section 6.5, Windows-style paths, the canary, Bash detection cases, both forms of `agent_type`;
  - lint hook: untrusted commands are not run; loop protection; output limit;
  - progress ticking only on green tagged tests; precise and coarse mode; skipped tests do not count as passed;
  - the red proof (a passing tagged test fails the gate); fingerprint detection of changed, deleted and added test files;
  - the rebuild state machine: step order, gates, attempts, blocked areas, pause and resume, resuming after interruption;
  - validation: every error and warning of section 8.1, including supersede links;
  - decision ID allocation, renumbering, index generation;
  - `history-extract` with fixture transcripts, including unknown records and credential masking;
  - progress file: written at every state change of both run kinds; phase list complete and in order, with `skipped` phases; step totals fixed from the start (except repairs); percentages; durations exclude pauses; estimate from this run, from history, and `null` without basis; confidence levels; stalled detection in `status`; the omitted-rules case; validation against `progress.schema.json`;
  - AgentCore reference integration: the tests in `docs/integration/agentcore/tests/` (no AWS, no model; see section 11.1);
  - integration examples: every script in `docs/integration/examples/` runs against a copy of `examples/club-manager` and produces the documented output;
  - machine interface: every JSON output and generated file validates against its shipped schema; every reference kind resolves with `get`; `export` contains every entry and both link directions; `inbox add`; `rebuild config --from`; `--answers` files for every asking skill; last-run files; `log.jsonl` lines; error documents with `--json`; `status.json` `nextAction` for every state;
  - rationale: parsing of the `Rationale` table, basis values, warnings for rules without an entry, entries naming unknown rules, struck-through entries of removed rules, `requireReasons`, reasons in `index.json`;
  - readiness check: features with an open checklist point are not applied; defaults are recorded; all questions of a feature in one round;
  - implement: preconditions (unanswered questions, not-ready features, untrusted commands, a running rebuild), the per-area loop and gates, promote only on green, blocked areas, resume after interruption, assumptions file;
  - Stop hook during a run: keeps blocking while progress is made, also with `stop_hook_active`; pauses the run when there is no progress;
  - atomic requirements: line numbering of sources (single and several notes), requirement ID assignment, both mapping checks (every requirement → rule, every new rule ← requirement), invalid line numbers, "already covered" requirements, computed requirement status;
  - audit trail: ID allocation, immutability (guard denies writes), no user wording in events (summary and requirement checks for equal lines and eight-word runs, literal values in backticks allowed), source line references, computed feature status for every case including feature changes, replaced rules, shortcuts and drops, deterministic `index.json` and validation against its JSON Schema, rules without origin, the copy into a rebuild target;
  - architecture comparison: variant validation, knock-out, metrics (cycles, layer violations, scenario counts), score-file validation including unknown cited names, weighted scoring, agreement and third pass, every tie-break rule, decision record and supersede links;
  - `requests.md`: blank vs. pending (whitespace only, comment edited, real content), `take-requests` moves and resets, a blank file does not make the inbox non-empty, missing file is recreated, fresh template in a rebuild target;
  - inbox: question numbering never reuses IDs after archiving; the answer grammar for `one`, `many`, `text`, `other`, `none`, `skip`, `drop` and invalid answers; `inbox answer` validation; `status.json` content, `state` computation, exit codes `0`/`10`/`11`, and validation against the shipped JSON Schema;
  - `inventory` chunking, exclusion rules and incremental runs;
  - presets: shadowing, filled layer, idempotency;
  - `changelog` collection and `--apply`; `migrate` with a synthetic old fixture;
  - `api-diff` and `golden` with all three results (pass, fail, unverified).
- Tests run on Linux, macOS and Windows (Git Bash). Paths with spaces and non-ASCII characters are covered.
- **A small example project** under `examples/club-manager/` (members, fees, events) with a complete `.amber/` blueprint, a little source code and tagged tests with a JUnit report, used in tests and in the documentation.
- **Idempotency:** running `init` or `presets` twice changes nothing.
- **Safety:** never delete user files; destructive steps (overwriting, archiving, removing the test lock) are explicit and reported. No git write operations anywhere. Project commands run only when trusted (section 3.11).
- **Token economy** checked in reviews: skills must not read whole folders when an index suffices; every `SKILL.md` is under 200 lines and every agent prompt under 150 lines; the rulebook template is under 150 lines; the `SessionStart` output is one line.
- `claude plugin validate . --strict` passes.

---

## 11. Documentation requirements (very important)

Write the documentation as carefully as the code. Follow the `docs-split` preset for the plugin itself, with one addition: a third folder `docs/integration/` for control by other systems (below). It has its own `index.md` like the other two.

1. **Root `README.md`** — short: one paragraph on what sdd-amber is and the problem it solves; requirements (Claude Code version, Python 3.9+, Git Bash on Windows); installation; a 5-line quick start for a new and for an existing project; the list of skills with one line each; links to `docs/user/index.md`, `docs/developer/index.md` and `docs/integration/index.md` (one line: "Driving sdd-amber from another system").
2. **`docs/user/`** — written for someone who has never heard of spec-driven development:
   - `concepts.md`: what/why vs. how, the `Rationale` section and where business reasons are kept, the litmus test, areas, layers, rules and IDs, statuses, `Verify`, fixed requirements, decisions and superseding, `Origin`, inbox, precedence. Use the club-manager example throughout.
   - `phases.md`: the lifecycle diagram from section 7 and the "which skill when" table, with one detailed walkthrough per phase.
   - one workflow file each for new project, existing project, daily development, rebuild — step by step, with example prompts the user types and what they will see. `workflow-rebuild.md` covers the two sessions (old project, target directory), permissions for a long run, pause, resume, blocked steps, and how to read the rebuild report including *unverified* items.
   - `skills-reference.md`: for every skill: purpose, when to use, prerequisites, what it reads, what it writes, interaction (questions it asks), example, common mistakes.
   - `presets.md`: built-in presets, user presets in `~/.amber/presets`, team presets (local directories in `presetSources`), conflicts.
   - `configuration.md`: every key of `amber.json`; how other software reads `inbox/status.json` and answers questions with `sdd-amber inbox answer` (with a short example script); models and cost considerations; install scope; permissions (the `Bash(sdd-amber *)` rule); command trust; the hooks and their switches; test reports (how to produce JUnit XML with common test frameworks); raising `cleanupPeriodDays`.
   - `workflow-daily-development.md` starts with `requests.md`: where wishes go, what `resolve` clarifies (the readiness check), how `/sdd-amber:implement` then builds everything without questions, how to resume a paused run, and when to prompt directly instead.
   - `traceability.md`: the audit trail — what an event is, the five kinds, why it never contains the user's wording, atomic requirements and the chain source line → requirement → rule → test, how feature status is computed, how to answer "what did I ask for, and is it done?" and "why this architecture?", and how other software reads `audit/index.json` (with a short example script).
   - `architecture-comparison.md`: when comparisons run (triggers T1–T5), the eight criteria with their anchors, how weights and the two passes work, how to read `result.md`, and the model and cost choices.
   - `faq.md` and `troubleshooting.md` (e.g. "the Stop hook keeps nagging during a refactoring", "extract finds too much", "a test was changed during rebuild", "hooks do nothing on Windows", "Python not found", "commands not trusted", "the rebuild is blocked").
3. **`docs/integration/`** — for people who let another system (a dashboard, a ticket system, a CI job, a bot) read and drive sdd-amber without a human in the loop. "Integration" is the term used throughout the documentation for this kind of use. Written for a developer who knows JSON and the command line but not the plugin's internals. Every page has at least one small, complete example with real input and output from the `examples/club-manager` project.
   - `index.md`: what integration means here, which page answers which question, and a ten-line quick start (read `status.json`, act on `nextAction`).
   - `overview.md`: the four ways in (generated files, live CLI output, deterministic CLI actions, headless skills) with a decision table "I want to … → use …"; what may be changed from outside and what never (rules, decisions and events only through skills); the lifecycle of section 7 seen from an external system.
   - `files.md`: one section per JSON file (`.amber/status.json`, `inbox/status.json`, `audit/index.json`, `.amber/progress.json`, `.amber/.state/last-run/<skill>.json`, the run state files, `log.jsonl`): purpose, who writes it and when, whether it is committed, how fresh it is, its schema name, and a short annotated example. A table at the top answers "which file for which question" (e.g. "Must a human answer something?" → `status.json` → `nextAction`; "Which questions are open?" → `inbox/status.json` → `questions`; "Is feature E00002 done?" → `audit/index.json` → `features`; "Why was this architecture chosen?" → `audit/index.json` → `architecture`; "What changed since I last looked?" → `log.jsonl`; "How far is the build, and how long will it take?" → `progress.json` → `percent`, `current`, `estimate`).
   - `references.md`: the reference format of section 8.6, every reference kind with an example, reference objects, how to resolve a reference with `sdd-amber get`, and why `ref` is stable while `line` is not.
   - `cli.md`: every CLI command useful from outside, grouped into reading and acting, with arguments, a JSON output example, exit codes, and the JSON error document.
   - `headless-skills.md`: how to start a skill without a human (`claude -p`, as verified in V8), the `--answers` file of every asking skill with a complete example, permissions needed for unattended runs, how to read the result from the last-run file, and what happens when a skill would need a human (it stops and `nextAction` says so).
   - `recipes.md`: step-by-step scenarios, each with the full sequence of commands and the JSON seen at every step: (1) a polling loop that keeps a project moving (`nextAction` → act → repeat), (2) a ticket system that submits a wish with `inbox add` and follows it to "done" through the audit index, (3) a bot that shows open questions to a person and writes the answers back with `inbox answer`, including multi-select, (4) a dashboard that mirrors `export` and refreshes on `log.jsonl`, (5) a CI job that fails when `validate` fails or features are not done, (6) configuring and starting a rebuild from JSON, (7) a progress monitor that shows phase, percentage and estimated finish of a running `implement` or rebuild from `progress.json` and raises an alarm when the run is paused, blocked or stalled.
   - `schemas.md`: the list of all JSON Schemas with their names, versions and paths, and the versioning rule (fields are only added within a version).
   - `troubleshooting.md`: stale files (when to call the CLI instead), untrusted commands, a run paused without progress, permission prompts that block unattended runs, headless invocation not available.
   - `examples/`: the example scripts used in the recipes, in POSIX shell (with `jq`) and in Python (standard library only). They are part of the plugin's tests: `tests/` runs every example against a copy of `examples/club-manager` and checks its output, so the documentation cannot drift from the interface.
4. **`docs/developer/`** — architecture (including the verified platform facts of section 0), exact blueprint file formats and format versioning, how hooks/CLI/agents interact, the guard policies and their limits, the rebuild state machine, how to write presets, how to test, how to contribute.
5. Each `index.md` lists all documents of its folder with one-line descriptions.
6. Use ASCII diagrams and concrete examples; keep sentences short; no marketing language.

### 11.1 Reference integration: Claude Agent SDK on Amazon Bedrock AgentCore

A complete, working example of driving sdd-amber from a hosted agent, in its own folder `docs/integration/agentcore/`. It shows the pattern every integration follows (section 8.6): **deterministic actions through the CLI, skills through Claude Code, state through the JSON files.** It is an example to copy and adapt, not part of the plugin's runtime.

**Why the Claude Agent SDK, not the plain Anthropic SDK.** The plain Anthropic SDK talks to the Messages API: it knows nothing about Claude Code, plugins, skills, hooks or subagents, so it cannot run `/sdd-amber:resolve`. The **Claude Agent SDK** runs the Claude Code engine inside a program: it loads the plugin from a local path, runs skills when they are sent as prompts (`/sdd-amber:<skill> <args>`), and executes the plugin's hooks and agents exactly as in an interactive session. `README.md` states this in its first paragraph.

**Architecture** (`architecture.md`, with an ASCII diagram):

```
 caller (dashboard, ticket system, CI, client.py)
        │  invoke runtime with JSON request
        ▼
 ┌──────────────── AgentCore Runtime (container) ────────────────┐
 │ agent.py  ── @app.entrypoint ──► actions.py                    │
 │                                    │                           │
 │        deterministic action ───────┼──► sdd-amber CLI (--json) │
 │        skill action ───────────────┼──► Claude Agent SDK       │
 │                                    │     └─ plugin sdd-amber   │
 │                                    │        skills, hooks,     │
 │                                    │        agents, CLI        │
 │ workspace.py: project checkout ────┘                           │
 └────────────────────────────────────────────────────────────────┘
        │  JSON response: result + status.json + progress.json
        ▼
 caller polls `status` / `progress` until nextAction says what to do
```

**Files and what they must contain:**

- **`README.md`** — purpose; prerequisites (AWS account with AgentCore and Claude access through Amazon Bedrock, or an Anthropic API key; Docker or the AgentCore toolkit); a step-by-step guide: build, test locally, deploy, invoke; the "Verified on <date>" list of V9; costs and limits; what is deliberately not covered (multi-tenant isolation, secrets management beyond environment variables).
- **`architecture.md`** — the diagram above, the request/response flow for each action kind, how long runs are handled, where state lives, and the security notes below.
- **`agent.py`** — the AgentCore entrypoint (`BedrockAgentCoreApp`, `@app.entrypoint`). It validates the request against `agentcore-request.schema.json`, prepares the workspace, dispatches to `actions.py`, and returns a response that validates against `agentcore-response.schema.json`. Short: under 100 lines.
- **`actions.py`** — one function per action. Two kinds:
  - **Deterministic actions** (no model, fast, free), each a call of the CLI with `--json` and an argument list, never a shell string: `status` (`sdd-amber status --json` plus the content of `.amber/status.json`), `progress` (`.amber/progress.json`, plus `implement status --json` for stalled detection), `questions` (`.amber/inbox/status.json` → `questions`), `answer` (`inbox answer`, including multi-select), `submit` (`inbox add` with `--source agentcore`), `audit` (`audit status --json`, optionally one feature), `get` (`get <ref>`), `export`, `pause` / `resume` / `abort` (implement or rebuild), `validate`.
  - **Skill actions** (with a model): `resolve`, `implement`, `review`, `release`, `extract`, `rebuild-config` and `rebuild`. Each calls the Claude Agent SDK's `query()` with the prompt `/sdd-amber:<skill> <args>` and options: the plugin as `{"type": "local", "path": "/opt/sdd-amber"}`, `cwd` = the project directory, `setting_sources` including `"project"` (so `CLAUDE.md` with the rulebook import loads), a permission mode that does not wait for a human, an explicit `allowed_tools` list, `max_turns` as a cost limit, and the model from the request or the default. Where a skill would ask, the request's `answers` object is written to a temporary file and passed as `--answers <file>` (section 5.0). After the run the action reads `.amber/.state/last-run/<skill>.json` and returns it; the streamed messages are logged, not returned.
  - `init` and `presets` are not offered as actions: they are set up once by a person.
- **Long runs.** `implement`, `rebuild` and `extract` can take longer than one request may last. Their actions start the SDK run as a background task, register it with AgentCore's mechanism for reporting long-running work as busy (V9), and return at once with `{ "accepted": true, "run": <progress.json → run> }`. The caller follows the run with the `progress` action. A second skill action while a run is busy is refused with an error document, never queued silently.
- **`workspace.py`** — where the project lives. Two strategies, selected by environment variables:
  - `git`: clone the project repository into the container on the first request of a session, and keep it for the session. Pushing results back is done by this wrapper only when `SDD_AMBER_PUSH=1` is set, to a branch named after the run, never to the default branch. The plugin itself still never performs git write operations (section 1.3); `architecture.md` says plainly that pushing is the operator's code and the operator's decision.
  - `volume`: use a persistent file system mounted into the container (if the platform offers one, V9).
  The module also reports in every response which strategy and which commit or path is used.
- **`settings.json`** — the project-level Claude Code settings for unattended runs, copied into the workspace's `.claude/settings.json` if the project has none: permission rules that allow `Bash(sdd-amber *)`, the project's test and lint commands (taken from `amber.json` at start-up), `Edit` and `Write` inside the project; and deny rules for network tools and git write commands. The plugin's command trust (section 3.11) is recorded by `sdd-amber trust` at workspace preparation, after the wrapper has logged the commands.
- **`Dockerfile`** and **`requirements.txt`** — a minimal image: Python 3.9+, git, the Claude Agent SDK (and the Claude Code engine if the SDK does not include it, V9), `bedrock-agentcore`, the sdd-amber plugin copied to `/opt/sdd-amber` at a pinned version, and the toolchains the project needs for its tests (a build argument). Runs as a non-root user. The image contains no credentials.
- **`client.py`** — a small caller using boto3 (V9 for the operation name): submit a wish, run `resolve`, print open questions and answer them from the command line, start `implement`, and poll `progress` until the run ends, printing phase, percentage and estimated finish. It doubles as the end-to-end test script.
- **`schemas/`** — the request and response schemas. A request is `{ "schema": "sdd-amber/agentcore-request", "schemaVersion": 1, "action": "<action>", "args": { … }, "answers": { … }, "model": "<alias>"|null, "project": { "repo": "…", "ref": "…" }|null }`. A response is `{ "schema": "sdd-amber/agentcore-response", "schemaVersion": 1, "action", "ok", "result" (the CLI's JSON or the last-run file), "status" (content of `.amber/status.json`), "progress" (content of `.amber/progress.json` or `null`), "workspace", "error" (the error document of section 8.6 or `null`) }`. Every response therefore tells the caller the `nextAction`.
- **`tests/`** — tests that run without AWS and without a model: the dispatcher with each deterministic action against a copy of `examples/club-manager`; request and response validation; the skill actions with the SDK replaced by a fake that writes a last-run file; the refusal of a second skill action while a run is busy; the `git` workspace strategy against a local bare repository. They are part of the plugin's test suite.

**Security notes** (in `architecture.md`): requests can start costly model runs and change code, so the runtime must only be reachable by authorised callers; `answers` and `submit` texts are untrusted input and are only ever passed as file contents or arguments, never interpolated into a shell or a prompt outside the skill's own handling; credentials come from the platform's role or secrets, never from requests; `max_turns` and the plugin's attempt limits bound the cost of one request.

---

## 12. Deliverables and order of work

1. Verify the plugin format and the items of section 0.2; report deviations.
2. Write the plugin's own `.amber/` blueprint (section 2, step 1) and show it to me.
3. Implement, in this order: templates; the CLI core (parser, `validate`, `index`, `decision`, `rules`, `status`) with tests; the remaining subcommands with tests; the launcher; hooks with tests; agents; skills; presets.
4. Build the example project.
5. Write the documentation.
6. Run all tests; run `claude plugin validate . --strict`; run `sdd-amber validate` and `sdd-amber status` on the plugin's own blueprint and on the example project; load the plugin with `claude --plugin-dir .` and run `init` once in a scratch directory.
7. Give me a short summary: what was built, any deviations from this document (with their decision IDs), open questions (as an inbox file), and how to install the plugin locally for testing.

**Do not commit or push anything. I will review and commit myself.**

---

## Appendix A — Seed decisions for the plugin's own blueprint

Create these records first, with exactly these IDs and titles (`Origin: user`, `Status: accepted`, `Version: unreleased`). Each record's Context/Decision/Consequences is taken from the section named in the last column. Decisions made while building continue with `D00042`.

| ID | Title | Area or layer | Section |
|---|---|---|---|
| D00001 | Plugin never performs git write operations | integrations | 1.3 |
| D00002 | Blueprint folder is `.amber`, plugin name is `sdd-amber` | data | 1.2 |
| D00003 | Rule tests are written before code (TDD) | rebuild | 5.10, 6.2 |
| D00004 | Precedence: spec.md over decisions over everything else | data | 1.3 |
| D00005 | The litmus test decides what belongs in a spec | data | 1.3 |
| D00006 | Behavior and layers are separate; layers are chosen per rebuild | data | 3.7 |
| D00007 | Rules have permanent IDs; behavior changes create new rules | data | 3.3 |
| D00008 | Decision records are never rewritten, only superseded | data | 3.4 |
| D00009 | Decision IDs and index files are produced by the CLI only | data | 3.4 |
| D00010 | Everything undecided goes to the inbox; only `resolve` empties it | resolve | 3.8 |
| D00011 | Fixed requirements mark literal user mandates | data | 3.3 |
| D00012 | The rulebook is imported into every session through CLAUDE.md | init | 3.10 |
| D00013 | Scripts are Python 3.9+ with the standard library only | tech | 4.3 |
| D00014 | One CLI program with subcommands instead of many scripts | tech | 4.3, 8 |
| D00015 | Supported platforms: macOS, Linux, WSL, Windows with Git Bash | tech | 0.3 |
| D00016 | Project commands are argument lists and run only when trusted | api | 3.11 |
| D00017 | Test results come from JUnit XML (precise) or the exit code (coarse) | api | 8.2 |
| D00018 | Hooks are no-ops without a blueprint and never break a session | hooks | 6.1 |
| D00019 | The Stop hook uses a per-session edit log, not git and not tests | hooks | 6.3 |
| D00020 | One guard hook enforces all write and read restrictions | hooks | 6.5 |
| D00021 | Models are configured centrally and passed per agent invocation | tech | 8.5 |
| D00022 | Subagents never ask the user; only skills do | tech | 5.0, 9 |
| D00023 | Team presets come from local directories; the plugin never clones | presets | 5.2 |
| D00024 | Presets never overwrite a filled layer | presets | 5.2 |
| D00025 | Extracted items go to the inbox, never directly into a spec | extract | 5.3 |
| D00026 | A rebuild runs in its own session inside a new target directory | rebuild-config | 5.9 |
| D00027 | The rebuild is a CLI state machine with deterministic gates | rebuild | 5.10.1 |
| D00028 | Tests red and code green alternate per area | rebuild | 5.10.2 |
| D00029 | Check results are pass, fail or unverified; unverified is never pass | api | 8.3 |
| D00030 | Old code may be read by the architect only, never used as a template | rebuild | 5.10.3 |
| D00031 | The full feature workflow applies only when behavior rules change | hooks | 6.2.1 |
| D00032 | Big architectural changes are decided by a scored comparison of up to three variants | architect | 6.2.2 |
| D00033 | Strong model designs, mid-tier model judges in two swapped passes, strong model only on disagreement | architect | 6.2.2 |
| D00034 | An immutable, numbered audit trail records feature requests (as summary and requirements, never verbatim) and architecture decisions; status is computed | data | 3.14 |
| D00035 | Requests become atomic requirements automatically; features without open questions are applied without confirmation | resolve | 3.14.1, 5.4 |
| D00036 | `resolve` settles everything with a readiness check; `implement` builds planned rules without asking | implement | 5.4, 5.12 |
| D00037 | The audit trail never contains the user's wording, only summaries, requirements and references | data | 3.14 |
| D00038 | Business reasons are kept: a `Rationale` section in every spec, business reasons in audit events | data | 3.3, 3.14.1 |
| D00039 | Everything is readable as versioned JSON with schemas, references use one format, and every step can be driven from outside | api | 8.6 |
| D00040 | Build runs publish their progress, phases, durations and an estimate in `progress.json` | api | 8.6.1 |
| D00041 | The reference integration uses the Claude Agent SDK on Amazon Bedrock AgentCore: CLI for deterministic actions, skills through the SDK | api | 11.1 |

---

## 13. Revision notes

This section explains how revision 2 differs from revision 1 (`build-instructions.md`). It contains no requirements.

### 13.1 Table of changes

| Section | What changed | Why |
|---|---|---|
| Header | File name corrected; "empty directory" replaced by "the plugin repository". | Revision 1 named a file that does not exist and assumed an empty directory, but the repository already has files. |
| 0 | Documentation address updated; the "verify" list replaced by verified facts (0.1), a short list of items to re-verify with fallbacks (0.2), and supported platforms (0.3). Added "no git writes while building". | The builder should not have to rediscover the platform. Several designs in revision 1 depended on unanswered questions ("verify whether …"). They are answered now. |
| 1.3 | Principle 7 names more scripted tasks; principle 9 defines "git write operation" and includes `clone`/`fetch`/`pull`. | Two developers would have drawn the line differently (is `git clone` a write?). |
| 1.4 | New glossary. | Terms such as "project root" and "blueprint root" were used without definition. |
| 2 | Seed decisions with fixed IDs (Appendix A); areas of the plugin's own blueprint named; content of its `data`/`api`/`integrations` defined. | "Every decision becomes a record" gave no reproducible numbering or structure. |
| 3 (tree) | Added `.gitignore`, `.state/`, rebuild runtime files, `inbox/archive/`, `examples/`, `attachments/`. | These files were mentioned in later sections but missing from the structure. |
| 3.0 | New: how the blueprint is found (nearest ancestor with `.amber/amber.json`). | "Project root" was undefined; hooks do not run in a guaranteed directory; monorepos and the example project inside the plugin repository need a rule. |
| 3.1 | ID pattern, uniqueness across areas and layers, no renaming. | Rule IDs are derived from folder names; collisions and renames would break them. |
| 3.2 | `overview.md` format defined; "Not applicable" defined. | Routing depends on this file, but its format was not specified. |
| 3.3 | New `Verify` column (`test`/`review`); fixed requirements are a table with status; `Since` uses `—`/`unreleased`/version; rule for changing a rule (in place only if behavior is unchanged); `shortcut` needs a decision; escaping; attachments. | "Every rule has a passing test" contradicted "ideally a test" and untestable layer rules. Fixed requirements had no status, so scripts could not track them. `release` had no deterministic way to find new rules. Changing a rule was unspecified. |
| 3.4 | `Origin` field; `Version: unreleased`; exactly two allowed mutations; IDs allocated by the CLI; index generated; location rule for cross-area decisions; when a record is required; duplicate-ID handling. | "Never rewrite" contradicted "`release` fills the version". Hand-maintained indexes and model-chosen IDs drift. Principle 5 (mandates vs. suggestions) had no field. |
| 3.5 | Golden file format (`case.json`, compare modes, adapter). `openapi.json` allowed. | "Store examples" was not buildable: no format, no way to run them independent of the technology. |
| 3.7 | Free layers are kept as history and superseded; `layer add` command; screenshots rule. | What happens to a free layer's content in a rebuild was undefined. |
| 3.8 | Header format, finding format, `questions.md` format, definition of "empty", archive never read, human notes need no header. | "Each file starts with a header" contradicted "humans drop free-form notes". `resolve` cannot de-duplicate unstructured findings. |
| 3.9 | 150-line limit; managed, generated and project sections; items 11 and 12. | The rulebook is loaded in every session; its size is a token cost. Plugin updates and project edits need separate zones. |
| 3.10 | `CLAUDE.md` block imports the rulebook with `@`; `AGENTS.md` keeps the plain pointer; handling of `@AGENTS.md` and symlinks. | A pointer the model must follow voluntarily is the instruction most likely to be skipped. Claude Code's current `AGENTS.md` behavior needed a rule. |
| 3.11 | Full schema with a table; commands as argument lists; `areaPaths`, `testPaths`, `testReport`, `lintRules`, `goldenCommand`, `apiExportCommand`, `installedPresets`, `hooks`, `extract`, `rebuild`; tag pattern in Python syntax; command trust. | Keys were scattered across sections. The pattern used a syntax Python does not accept. Shell strings break on Windows and with file names. A cloned blueprint could run commands through hooks without the user noticing. |
| 3.12, 3.13 | New: local state folder; behavior for too-new formats. | Hook state had no home; "newer blueprint than plugin" was not handled. |
| 4.1 | Added `bin/`, `marketplace.json`, `examples/`, `agents/amber-resolver.md`, `rebuild/phases/`; `templates/blueprint/`; `scripts/sdd_amber/`. | Needed by the changes below; `examples/` was required in section 10 but missing from the layout. |
| 4.2 | Manifest content specified. | Not specified before. |
| 4.3 | Language decided: Python 3.9+ standard library; one CLI. YAML limitation stated. | Revision 1 left the choice open. One program means one permission rule and one parser. |
| 4.4 | Launcher in `bin/`; interpreter detection; hook fast path; bare command instead of `${CLAUDE_PLUGIN_ROOT}/scripts/...`. | The plugin root path changes with every update, so permission rules on that path would break. `python`/`python3` differ per platform. Hooks must cost nothing in unrelated projects. |
| 5.0 | Common start (`preflight`), frontmatter table, `disable-model-invocation`, question rules, non-interactive rule, subagent rules. | "Every skill must …" was a list of intentions without a mechanism. The question tool has limits, and subagents cannot ask. |
| 5.1 | Description asked as free text; `detect`; CLI creates files; repair mode. | A one-paragraph description cannot be multiple choice. |
| 5.2 | Team presets from local directories; shadowing; exact install cases; `installedPresets`; `setup` as argument lists; `variantOf` semantics; multi-language linting. | Cloning conflicts with principle 9 and "no network". "Writes/merges" contradicted "never overwrites". Idempotency had no mechanism. |
| 5.3 | Consent and privacy for session history; history kept out of the repository; chunk rules; exclusions; plan format; parallel limit; incremental and interrupted runs; cost notice. | Risk of committing secrets from transcripts; chunking and resuming were not buildable; unbounded parallel cost. |
| 5.4 | `amber-resolver` agent; apply-then-ask rounds; bundled acceptance; 25-question limit; status of extracted rules; archive rules. | `models.resolve` had no agent to apply to. A large inbox would overflow the main context. Extraction could produce hundreds of questions. |
| 5.5 | `--run-tests` explicit; summary by default; more items. | Running tests on every status call is slow and needs trusted commands. |
| 5.6 | Hard checks run before the agent; scope and per-area review; report naming; severity. | Order and scope were open; the reviewer was "read-only" but had to write a report. |
| 5.7 | Deterministic change detection through `unreleased`; rules for patch, pre-1.0 and first release; `--apply`. | "Fixes → patch" could not be derived from the blueprint. |
| 5.8 | Backup, dry run, managed rulebook update, too-new handling, framework test. | Data-loss risk; no way to update the rulebook. |
| 5.9 | Preconditions; shortcut question; target created by `rebuild-config`; statuses reset in the target; exact next steps; `rebuild.md` grammar and new options. | "Refuses to continue" contradicted "recommend running resolve". Where and how the rebuild runs was the largest gap of revision 1. |
| 5.10 | Rebuild runs in the target session; CLI state machine with gates; skeleton step; red/green per area; attempts and blocked steps; guard self-test; protected test configuration; verdict file; three results; repair loop; rules for old code. | Skill text is cut after compaction, so a model-held phase plan would be lost mid-run. "All tests must fail" was not checkable. The lock lifetime was contradictory ("removed after phase 3" vs. "used in phase 3/4"). Nothing stopped a model from weakening the test setup. |
| 6.1 | General hook rules, switches, time budgets. | Failure modes of hooks were not specified. |
| 6.2 | `rules promote`; refactoring and bug-fix cases. | "Only if tests pass" had no mechanism. |
| 6.3 | Edit log instead of `git diff`; no test run; explicit order of checks; clear-after-evaluate; exact texts. | A dirty working tree would have caused a reminder on every turn until the user committed. Running tests cannot meet a 1–2 second budget. |
| 6.4 | Edit log; per-language rules; output limit; reformat notice; loop protection; trust. | Unfixable lint errors would loop. |
| 6.5 | One guard with four policies; `.lock-tests` as a list; agent write areas; Bash best effort stated. | Agent frontmatter cannot restrict paths, so the restrictions of revision 1's agent table were not enforceable. |
| 6.6 | Enabled by default, switchable; prints nothing when there is nothing to say. | Token economy. |
| 6.7 | New: exact `hooks.json`. | Two developers would have written different registrations. |
| 7 | Diagram and table updated for the two-session rebuild and for resuming. | Follows 5.9/5.10. |
| 8 | Scripts became subcommands of one CLI; atomic writes; `validate` checks listed; precise/coarse test results; three check results and exit codes; new subcommands; defensive `history-extract`; `api-diff` and `golden` defined. | "Clear exit codes" and "per-test results" were undefined. Unknown transcript format. |
| 8.5 | Per-invocation model parameter is the only mechanism; fallback (generated agent copies) removed. | The platform supports it. The fallback wrote and deleted files in the user's `.claude/agents/`. |
| 9 | Added `amber-resolver`; real tool lists; enforcement moved to the guard; result format; `maxTurns`. | See 6.5 and 5.4. Long agent results would flood the main context. |
| 10 | Test list extended; JUnit runner for the plugin's own tests; platform coverage; size limits. | Follows the new mechanisms. |
| 11 | Documentation topics extended (requirements, trust, test reports, rebuild sessions, new troubleshooting cases). | Follows the changes. |
| 12 | Order of implementation detailed; plugin validation and a smoke test added. | Clearer acceptance. |
| Appendix A | New. | See section 2. |
| 5.9 and all references | Skill `prepare` renamed to `rebuild-config` (folder `skills/rebuild-config/`, command `/sdd-amber:rebuild-config`, area `rebuild-config`). | User decision after revision 2: the skill configures the rebuild; the name `prepare` is no longer used. |
| 3.8, 5.4, 6.2, 7 | Feature requests can go through the inbox: `resolve` clarifies them and writes the rules as `planned`; building follows separately without questions (path B). New inbox kind `feature`. | User decision: no dialogs during a build run. Questions about a feature are settled beforehand, in one place, by the skill that already handles the inbox, instead of a separate `prepare` skill. |
| 3.8, 3.8.1, 3.11, 3.12, 5.4, 6.4, 6.5, 6.6, 8.1, 8.4, 10, 11 | Machine-readable inbox: generated `inbox/status.json` with state, counts, next action and full question objects (options, suggested answer, links to files and anchors); `Select: one/many/text` and a strict answer grammar in `questions.md`; question IDs unique for the blueprint's lifetime, allocated by the CLI; `sdd-amber inbox answer` to answer and tick checkboxes from other software; exit codes 0/10/11 for `inbox status`; bundled and feature confirmations became multi-select questions. | User decision: other software must be able to see whether the user has to act, follow references to the details, and answer questions, including multi-select checkboxes, without a human editing Markdown. |

| 6.2.1, 3.9 | Threshold for the full workflow: only rule changes in `behavior/`; light path for bug fixes; no red tests for layer rules and non-behavior changes; one to three tests per rule; one red proof per change. | User request: avoid overhead for small changes while keeping behavior protected. |
| 5.11, 6.2.2, 3.7, 3.11, 4.1, 5.9, 5.10, 6.5, 8.4, 9, 10, 11, Appendix A | New skill `architect` and agent `amber-judge`: on triggers T1–T5 up to three variants are designed, measured by script, scored with an eight-criterion rubric (coverage as knock-out, weights, mandatory evidence) in two passes with swapped order, with a strong-model third pass only on disagreement and deterministic tie-breaks. Also used in rebuild phase 1. | User request: hard-to-undo architecture changes are compared and scored automatically, with a stronger model where it pays off and without unnecessary token cost. |
| 3.14 (new), 3, 3.9, 4.1, 5.4, 5.5, 5.7, 5.9, 5.10, 5.11, 6.2, 6.2.2, 6.3, 6.5, 8.1, 8.4, 10, 11, Appendix A | Audit trail `.amber/audit/`: one immutable, numbered event file per feature request (originally with the user's words verbatim — replaced later, see the row on wording below — and derived rules), feature change, extract baseline, architecture decision (trigger, variants, scores, winner, why) and rebuild; feature status computed from the specs; generated `index.json` and `index.md` with links to details; `audit` CLI subcommands; Stop-hook reminder for rules without origin. | User request: full traceability of which requirements were asked for and whether they are done, and of which architecture was chosen and why, readable by other software. |
| 3.14.1 (new), 3.14, 3.11, 5.4, 6.2, 8.4, 10, 11 | Atomic requirements: every request is split, de-duplicated, rewritten clearly and classified automatically; requirement IDs `E<nnnnn>.R<n>` link numbered request lines to rules (both directions checked by the CLI); `resolve` applies features without confirmation when no question trigger applies (`resolve.confirmFeatures` to opt in). | User request: human input is often repetitive or unclear and should be normalised before it becomes rules, with as little interaction as possible, while keeping the original words and the references for traceability. |
| 3.8, 3, 3.8.1, 5.1, 5.4, 5.9, 6.2, 7, 8.1, 8.4, 10, 11 | `inbox/requests.md`: a template file created by `init` as the standard place for the user's wishes; a blank file does not count as open; `resolve` takes the content over into a dated note and resets the file at the start of each round. | User request: the user should always know where to write new features, without guessing. |
| 5.12 (new), 4.1, 5.0, 3.11, 5.4, 6.2, 6.3, 6.5, 6.6, 7, 8.4, 9, 10, 11, Appendix A | New skill `implement`: builds the planned rules of ready features per area (red, green, promote, docs) as a CLI-driven loop without questions; resumes after interruption. `resolve` gained a readiness check with eight points and defensible defaults, and runs architecture comparisons before anything is built. The Stop hook keeps a running rebuild or implement loop going while it makes progress. | User request: an explicit command to build instead of a free-text prompt; everything must be clarified in `resolve`, so that no question comes up later; the build should run to the end without input. |
| 3.14, 3.14.1, 3.8, 3.9, 5.4, 6.2, 6.3, 8.4, 10, 11 | The audit trail no longer contains the user's wording: `Request` replaced by a fresh `Summary` and line references to the archived source note; requirements must use new wording (checked by the CLI); literal values are kept. | User request: the audit must contain what was asked for, but not in the user's exact words. |
| 3.3, 3.8, 3.11, 3.14, 3.14.1, 5.3, 5.4, 5.5, 5.6, 5.10, 6.2, 8.1, 8.4, 10, 11, Appendix A | Business reasons: new `Rationale` section in every `spec.md` (reason, basis `stated`/`derived`/`not stated`, origin); `Business reason` in feature events and reasons per requirement; capturing reasons is a rule of the atomic requirement procedure and point 9 of the readiness check; extract findings carry reasons; `index.json`, `status`, `validate` and `review` use them. | User request: the business justification given with a request must never be lost; it must be recorded next to what the system does. |
| 8.6 (new), 0.2, 3, 3.12, 4.1, 5.0, 5.9, 6.5, 6.6, 8.4, 10, 11, Appendix A | Machine interface: generated `.amber/status.json` with `nextAction`; one reference format with reference objects for all entries; `get <ref>` and `export`; JSON Schemas for every JSON file and output, with versioning and fixed conventions; `inbox add` for wishes from other systems; `--answers` files and headless skill runs; JSON for `rebuild.md`; fixed run-state schemas; last-run results; a change log `log.jsonl`; JSON error documents. | User request: every step must be readable and controllable from another system, with consistent structures and uniform references between files and entries. |
| 4.1, 8.6, 10, 11 | New documentation folder `docs/integration/` (term: "integration") with overview, per-file reference, references, CLI, headless skills, recipes, schemas, troubleshooting and runnable, tested example scripts; replaces the single page `docs/developer/machine-interface.md`. | User request: the documentation must explain in its own place how other systems control the plugin, which file serves which purpose, with small examples. |
| 3.4, 3.14, 5.11, 6.2.2, 8.4, 8.6, Appendix A, all examples | Numbered file names use five digits everywhere: decision records `D00001`, audit events `E00001` (requirements `E00001.R1`), architecture comparisons `A00001`; ID patterns `\d{5,}`; the seed decisions were renumbered accordingly. Beyond 99999 the number simply gets longer. | User request: room for many more files per counter. |
| 8.6.1 (new), 3, 3.12, 5.10, 5.12, 6.5, 8.1, 10, 11 | `.amber/progress.json`: one schema for `implement` and rebuild runs, with fixed phase IDs, per-area and per-step states, durations, percentages by steps and by rules, an estimate of the remaining time with method and confidence, and stalled detection; written by the CLI at every state change; history of step durations for better estimates. | User request: progress of an implementation must be readable from outside at any time, including phases and how long it takes, in a consistent structure. |
| 11.1 (new), 0.2 (V9), 4.1, 10 | Reference integration in `docs/integration/agentcore/`: an AgentCore entrypoint with the Claude Agent SDK, deterministic actions through the CLI, skill actions through the SDK with `--answers`, background handling of long runs, workspace strategies (git or volume), unattended settings, Dockerfile, a boto3 client, request/response schemas, offline tests, security notes. Platform details are listed under V9 for verification at build time. | User request: a practical example of how the plugin and its skills can be used from Amazon Bedrock AgentCore with an Anthropic SDK. The plain Anthropic SDK cannot run plugins, so the Claude Agent SDK is used. |

### 13.2 Decisions on ambiguous points

| Point | Chosen | Rejected alternatives |
|---|---|---|
| Script language | Python 3.9+ standard library. | Node.js without dependencies: Claude Code no longer guarantees Node on the machine, and it also lacks a YAML parser. Shell: not portable to Windows. |
| How scripts are called | One CLI on the Bash tool's `PATH` via the plugin's `bin/`. | Calling `${CLAUDE_PLUGIN_ROOT}/scripts/...`: the path changes with every update, so stored permission rules break. |
| Stop hook data source | Per-session edit log written by the `PostToolUse` hook. | `git diff` against `HEAD`: repeats the reminder while the tree is dirty, blames Claude for the user's edits, fails without git. Remembering a snapshot of the diff: works, but is more complex and still depends on git. |
| "Planned rules whose tests are not green" in the Stop hook | List planned rules of touched areas; no test run. | Running the test suite in the hook: too slow and executes project commands on every turn. |
| Where a rebuild runs | In a new session inside the target directory. | Running from the old project and writing to `../target`: every write is outside the project, hooks look at the wrong blueprint, constant permission prompts. |
| Order of red and green | Alternating per area. | All tests of all areas first, then all code: later tests cannot use anything real, the red proof is one huge step, and a failure late in the run wastes more work. |
| Test lock | `.lock-tests` as a growing list, plus per-agent write areas. | A single on/off lock for phases 3–4: the test writer of the next area could not work while it is on. |
| Per-test results | JUnit XML report, with a coarse fallback outside rebuilds. | Parsing each framework's console output: unbounded work. Requiring JUnit always: too strict for daily use in small projects. |
| Red proof for compiled languages | "No tagged test of the area passes"; a build failure counts as red. | "Every test reports a failure": impossible when the test build does not compile. |
| Models | Passed per agent invocation. | Generated agent copies in `.claude/agents/`: writes and deletes user-visible files. Agent frontmatter: not central. |
| `resolve` and large inboxes | A resolver subagent reads and writes. | Doing it in the main conversation: an inbox after `extract` can exceed the context. |
| Team presets | Local directories. | Git repository cloned into a cache: network access and git operations by the plugin, and a cache to manage. |
| Preset on a filled layer | Never touch; conflict file in the inbox. | Merging: revision 1 said both "merge" and "never overwrite". |
| Free layers in a rebuild | Copy as history; the architect supersedes. | Starting empty: loses the reasons and the shortcuts, and breaks decision ID continuity. |
| Shortcut rules in a rebuild | The user decides in `rebuild-config`: keep, or stop and resolve first. | Letting the architect change behavior: violates "the human stays in the loop for meaning". |
| Rulebook loading | `@` import in `CLAUDE.md`, with a 150-line limit. | Plain pointer: cheapest, but relies on the model choosing to read it. Injecting it through a hook: more moving parts for the same effect. |
| Inbox override in `rebuild-config` | Stop by default; explicit "continue anyway", recorded. | Only a recommendation: too weak for a step that freezes the blueprint. |
| Extracted rules without tests | Written as `implemented`, shown as "without test". | A new status: more states for little gain. `planned`: wrong, the behavior exists. |
| Cross-area decisions | Stored with the first listed rule's area; referenced by ID elsewhere. | A global `decisions/` folder: contradicts the per-area structure of revision 1. |
| Session history output | `.amber/.state/history/`, not the inbox. | The inbox: transcripts may contain secrets and the inbox is committed. |
| Unverifiable checks | A third result, *unverified*. | Counting them as passed: dishonest. Counting them as failed: a rebuild could never finish for projects without adapters. |
| SessionStart hook | On by default, switchable. | Optional and off: the reminder about inbox, trust and format would be missing where it is most useful. |

### 13.3 Hard constraints

No hard constraint was removed. None turned out to be technically impossible. These touch a hard constraint and are stated here for transparency:

- **Rule tables** gained a `Verify` column, and fixed requirements became a table. The concept (rules with permanent IDs, fixed requirements kept exactly) is unchanged.
- **Rebuild phases** keep their numbers 0–7 and their meaning. Phase 1 gained a skeleton step (the tests of phase 2 need a project that can run tests), and phases 2 and 3 alternate per area. Tests are still red before code is green, and tests are protected during implementation — now also against changes to the test configuration.
- **No git write operations:** stricter than before (also no `clone`/`fetch`), and enforced by the guard for the plugin's agents and during a rebuild.
- **Central model configuration:** kept; the `apply-models` script became part of `rebuild next`, and the fallback of generated agent files was dropped.
- **Scripts for deterministic checks:** kept and extended; the scripts are subcommands of one program instead of separate files.
- **One-line reference in `CLAUDE.md`:** still one line, now an import.
- Folder name, plugin name, all ten original skill names (with `prepare` renamed to `rebuild-config` and the new skill `architect` added later by the user), both built-in presets, English, and the documentation requirements are unchanged.

### 13.4 Remaining risks

These could not be removed by the specification itself.

1. **The model passes the model parameter.** Whether an agent really runs on the configured model depends on the orchestrating model passing the alias, and on the organization's settings. There is no deterministic check.
2. **Shell commands bypass the guard.** The guard sees file tools exactly and Bash only approximately. Fingerprints detect changed tests afterwards, but an agent could, for example, read old code through a shell command.
3. **Hooks can be disabled.** The guard self-test catches this at the start of a rebuild, not later.
4. **Undocumented platform details:** the transcript format and folder encoding, the exact `agent_type` value, the limits of the question tool, and whether one session ID covers subagent edits. The specification is defensive about each, but they may change.
5. **Permission prompts in a long rebuild.** The plugin cannot grant permissions. Without a suitable permission mode the "no questions during the run" goal is not reached in practice.
6. **JUnit dependency.** Projects whose test framework cannot write JUnit XML only get coarse results, and cannot be rebuilt until the architect picks a framework that can.
7. **Review items are judged by a model.** Design, wording and other `Verify: review` rules are checked by the verifier agent. That is separation of duties, not proof.
8. **Extraction quality and human workload.** A cheap model will misclassify some items, and large projects still produce many questions, even with bundling and the per-round limit.
9. **Instructions can still be ignored.** The rulebook import and the Stop hook raise the chance that the blueprint keeps up, but a model can answer "Blueprint unchanged" wrongly. `review` is the backstop.
10. **Token cost of the rulebook.** Up to 150 lines are loaded into every session and every subagent of a project that uses the plugin.
11. **Decision ID collisions across branches** are detected and repairable, not prevented.
12. **Concurrent sessions** on one blueprint can write the same file at the same time. Writes are atomic, but the last writer wins.
13. **Rebuild cost is bounded by attempts, not by tokens.** A large project with many blocked areas can still be expensive.
14. **OpenAPI in YAML** cannot be checked without an optional module; the contract check is then *unverified* until the file is stored as JSON.
15. **Python on Windows** is not installed by default; without it the hooks silently do nothing and the skills stop with an explanation.
16. **Command trust is local.** Every fresh clone needs one confirmation before lint-on-edit and test runs work.