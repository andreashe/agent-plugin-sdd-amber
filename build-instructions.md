# Build Instructions: `sdd-amber` — a Claude Code Plugin for Spec-Driven Development

> **How to use this file:** Open Claude Code in an empty directory and say:
> *"Read `sdd-amber-build-instructions.md` completely and build the plugin exactly as described. Follow the bootstrap procedure in section 2."*
>
> Everything in this document is a requirement unless it is explicitly marked as a suggestion.

---

## 0. Before you start (instructions for Claude Code)

1. **Read this whole document before writing anything.** It is long on purpose. Many sections depend on each other.
2. **Verify the current Claude Code plugin format** against the official documentation (https://docs.claude.com, Claude Code → Plugins, Skills, Subagents, Hooks) before creating files. In particular verify:
   - the plugin manifest location and schema (expected: `.claude-plugin/plugin.json`),
   - the skill layout (expected: `skills/<skill-name>/SKILL.md` with YAML frontmatter `name` and `description`),
   - the subagent layout (expected: `agents/<agent-name>.md` with frontmatter including `name`, `description`, `tools`, `model`),
   - the hook configuration (expected: `hooks/hooks.json`), the available hook events (`Stop`, `PreToolUse`, `PostToolUse`, `SessionStart`, …), the hook input JSON (including `stop_hook_active`) and how a hook blocks or sends feedback back to Claude,
   - the `${CLAUDE_PLUGIN_ROOT}` variable for referencing files inside the plugin,
   - whether a subagent's model can be overridden at invocation time.
   If anything in this document conflicts with the current documentation, **follow the documentation** and record the deviation as a decision (see section 2).
3. **All files, code, comments, documentation and messages of the plugin must be in English.**
4. **Ask before guessing.** If something in this document is ambiguous and the choice is expensive to undo, ask me. For small choices, decide, and record it as a decision.

---

## 1. Purpose and core idea

### 1.1 The problem

When software is developed with AI models, the source code is only the *how*. The *what* and the *why* — which problem is solved, which rules apply, which choices were deliberate and which were accidents or shortcuts — gets lost. Later, a stronger model asked to rebuild the software from the old code will treat every flaw of the weaker model as intent.

### 1.2 The solution

`sdd-amber` continuously records the *what* and the *why* in a project folder named **`.amber/`** (the "blueprint"), separate from the code, in plain language. It keeps that record up to date automatically during normal development, and it can later drive a **full rebuild** of the software by a different (usually stronger) model, using the blueprint and behavior tests — not the old code — as the source of truth.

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
7. **Scripts where nothing may go wrong, models where judgment is needed.** Deterministic checks (status, progress lists, fingerprints, diffs) are scripts, not model instructions.
8. **Token economy.** Never load the whole blueprint. Read the table of contents, pick the relevant area, read only that. Use cheaper models for bulk work; use expensive models only where deep reasoning pays off (architecture).
9. **The plugin never runs `git commit`, `git push` or any other git write operation.** Committing is always left to the user. Read-only git commands (`git status`, `git diff`, `git log`) are allowed.
10. **The human stays in the loop for meaning.** Everything uncertain goes to the inbox as a question, never silently into the spec.

---

## 2. Bootstrap procedure (chicken-and-egg)

The plugin does not exist yet, so it cannot record its own blueprint. Do this:

1. **Step 1 — Write the plugin's own `.amber/` by hand** from this document, following the exact structure in section 3. Every decision in this document becomes a numbered decision record (for example `D0001 – Plugin never performs git write operations`, `D0002 – Blueprint folder is .amber, not blueprint`, `D0003 – Rule tests are written before code (TDD)`, …). Every skill gets its own area under `behavior/`.
2. **Step 2 — Build the plugin from that blueprint.** This is the first real test of the concept.
3. **Step 3 — Dogfooding.** Once the plugin works, it is installed for its own repository and maintains its own blueprint from then on.

Show me the blueprint from step 1 for review before starting step 2.

---

## 3. The `.amber/` folder (the blueprint) — structure in a user project

```
my-project/
│
├── CLAUDE.md                     ← ONE short reference line to .amber/README.md
├── AGENTS.md                     ← same one-line reference (for other AI tools)
├── CHANGELOG.md                  ← output of the `release` skill, never a source
├── README.md                     ← project readme (short, see docs preset)
├── docs/                         ← output, never a source
├── src/
├── tests/
│
└── .amber/
    │
    ├── README.md                 ← ALL rules for working with the blueprint
    ├── amber.json                ← format version + settings (machine-readable)
    ├── rebuild.md                ← only created by `prepare`
    │
    ├── inbox/                    ← everything not yet decided
    │   ├── questions.md          ← open questions for the human
    │   └── *.md                  ← notes, findings, reports
    │
    ├── behavior/                 ← ALWAYS carried over in a rebuild
    │   ├── overview.md           ← what, for whom, why + list of all areas
    │   │
    │   ├── <area>/               ← one folder per domain area (e.g. members, fees)
    │   │   ├── spec.md
    │   │   └── decisions/
    │   │       ├── index.md      ← ID | title | status | version
    │   │       ├── D0001-monthly-billing.md
    │   │       └── D0003-half-fee-from-july.md
    │   │
    │   ├── data/                 ← domain model + data that must survive
    │   │   ├── spec.md
    │   │   └── decisions/
    │   ├── api/                  ← interfaces the software OFFERS
    │   │   ├── spec.md           ← consumers, auth, rate limits, versioning
    │   │   ├── openapi.yaml      ← (if REST) the exact contract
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
        │   └── decisions/
        ├── copy/                 ← tone, wording, du/Sie, error messages, labels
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

### 3.1 Naming rules

- Every area and every layer folder contains **exactly the same standard files**: `spec.md` and a `decisions/` folder with `index.md`. The folder name says what it is about. No double naming like `tech/tech.md`.
- Areas are named after **domain concepts a non-developer would use** (members, fees, events), **not** after code folders. Ideally the code mirrors the area names (`src/fees` ↔ `.amber/behavior/fees`), so the stop hook and humans can map one to the other.
- The plugin must work with any area names; `members/fees/events` are only examples.

### 3.2 How areas are chosen (used by `init`, `extract` and normal development)

- An area is a cohesive domain topic with its own rules and vocabulary (a "bounded context" in Domain-Driven Design terms).
- Start small: 3–8 areas for a typical project. Split an area only when its `spec.md` gets too big (rule of thumb: > ~300 lines) or when it clearly contains two vocabularies.
- `data/`, `api/` and `integrations/` are **cross-cutting standard areas** and exist in every blueprint (possibly with "Not applicable" as content).
- Every area must be listed with a one-line description and keywords in `behavior/overview.md`, so Claude can route a request ("add a family discount") to the right area without being told file names.

### 3.3 `spec.md` format (areas and layers)

```markdown
# <Area name>

<!-- amber:area id=fees -->

## Purpose
One or two sentences: what this area is for and whose problem it solves.

## Rules
| ID      | Rule                                                        | Status      | Since | Decision |
|---------|-------------------------------------------------------------|-------------|-------|----------|
| fees-1  | A child pays 30 EUR per year.                               | implemented | 1.0.0 | —        |
| fees-2  | An adult pays 60 EUR per year.                              | implemented | 1.0.0 | —        |
| fees-3  | Members joining from July onwards pay half the yearly fee.  | implemented | 1.2.0 | D0003    |
| fees-7  | Families with 3+ members get 20% off the total.             | planned     | —     | D0009    |

Rules are written as concrete, testable examples where possible
("Given … when … then …" is allowed for complex rules).

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.
- fees-F1: The bank export must use format XYZ exactly as specified in <link/attachment>.
  Source: user instruction, session 2026-03-10.

## Out of scope
What this area deliberately does NOT do.

## Open points
Links to inbox items, if any.
```

- **Rule IDs** are `<area>-<n>` (fixed requirements: `<area>-F<n>`), never reused, never renumbered.
- **Rule status:** `planned` → `implemented` (only when its test is green) → or `removed` (rule stays in the table, struck through, with the decision that removed it). Optional: `shortcut` for implemented-but-known-to-be-a-workaround.
- **Layer specs** use the same format. Layer rules are as language-independent as possible; concrete tools are listed in a separate section `## Current tools (replaceable)`.

### 3.4 Decision records (`decisions/`)

This is the established *Architecture Decision Record (ADR)* pattern, used here for both technical and domain decisions ("decision log"). One file per decision:

```markdown
# D0003 – Half fee for members joining from July

- Status: accepted            (accepted | superseded by D00xx | rejected | shortcut)
- Date: 2026-11-02
- Version: 1.2.0
- Supersedes: D0001
- Rules: fees-3

## Context
Monthly pro-rata billing (D0001) was too complicated for the treasurer.

## Decision
Two tiers only: full fee before July, half fee from July.

## Consequences
Slightly less fair for members joining in late June; accepted.

## Alternatives considered
- Monthly pro-rata (D0001) – rejected, see context.
```

Rules:
- IDs are global per blueprint, four digits, ascending: `D0001`, `D0002`, … File name `D0003-short-kebab-title.md`.
- **Never delete or rewrite old decisions.** When superseded, change only the old record's `Status:` line to `superseded by D00xx`, and set `Supersedes:` in the new one. Links work in both directions.
- `decisions/index.md` is a table: `ID | Title | Status | Version`. Claude reads the index first and opens individual records only when needed (via the `Decision` column in the spec).
- Status `shortcut` marks deliberate workarounds that a rebuild **may** improve. This is one of the most valuable pieces of information for a rebuild.
- Superseded decisions are read only when Claude is about to reintroduce something — to avoid redoing what was already rejected.

### 3.5 The cross-cutting areas

- **`data/`** — the domain model: entities, their attributes, relationships, invariants and lifecycle, described language-independently (no DTO class names). Plus, very important: **which persisted data must survive a rebuild** (existing database, files, formats) and any migration requirements. A rebuild must never silently lose existing user data.
- **`api/`** — every interface the software *offers*: REST (with `openapi.yaml` as the exact contract), CLI commands and flags, file formats it writes, events/messages it emits. These are contracts: a rebuild must keep them exactly unless the user decides otherwise.
- **`integrations/`** — everything external the software *uses*: external programs/commands it executes (exact command lines, expected exit codes and outputs), third-party services, files it reads, environment variables, configuration. These are also contracts.
- **Golden files:** for important inputs/outputs, store example input and expected output under `behavior/<area>/examples/` (or `api/examples/`). They are used by the hard checks in `rebuild` and `review`.

### 3.6 Other behavior aspects every spec should consider

`overview.md` and the area specs should cover, where relevant: domain rules; inputs and outputs; UI flows (what the user can do and see, not how it looks); error behavior (invalid input, network failure, corrupt files); permissions and roles; non-functional requirements (performance, data volume, security); data that must be preserved.

### 3.7 Layers

Layers are recorded continuously, exactly like behavior, but at rebuild time the user chooses per layer: **keep** (the rebuild must follow it) or **free** (the rebuild may decide anew). Appearance goes into `layers/design`, never into behavior: "There is a delete button" is behavior; "The delete button is red" is design.

- `layers/tech` holds classic ADRs (language, frameworks, database, architecture style).
- `layers/docs` holds the *rules* for documentation; the documentation itself lives in `docs/` and is an output.
- `layers/linting` holds language-independent quality rules plus the current tools (replaceable). If the language changes in a rebuild, the rules stay and the architect picks matching tools (e.g. Ruff → Clippy + rustfmt) and records a decision.
- New layers (e.g. `accessibility`) can be added at any time by creating a folder with the standard files and registering it in `.amber/README.md` and `amber.json`.

### 3.8 The inbox

`inbox/` is the single place for everything that is not decided yet. Both humans and skills write into it; only `resolve` empties it.

- **Humans** drop free-form notes there: ideas, corrections, "the export must also support CSV", or fundamental new technical requirements. Writing a note into the inbox is the recommended way to change the blueprint deliberately.
- **Skills** drop findings there: `extract` results, `review` findings, rebuild assumptions and verification reports, preset conflicts, migration notes.
- `questions.md` is generated by `resolve`: numbered questions with context and suggested answers, so the human can answer inline.
- Each inbox file starts with a small header: `source`, `date`, `kind` (note | finding | question | report), `areas`.

### 3.9 `.amber/README.md` (the rulebook)

This file contains **all** working rules, so that `CLAUDE.md` needs only one line. It must contain at least:

1. What `.amber/` is (two sentences, for humans who don't know the plugin).
2. Precedence: `spec.md` > `decisions/` > anything else. `CHANGELOG.md`, `docs/` and source code are never sources.
3. The litmus test (section 1.3) and examples of what does and does not belong in a spec.
4. The routing procedure: before any change, read `behavior/overview.md`, pick the affected area(s), read only those `spec.md` files and the decision index entries referenced by the affected rules.
5. The feature workflow (section 6.2): spec first (status `planned`), tests red, code green, status `implemented`, decision record if a choice was made.
6. How to record decisions and supersede old ones.
7. How to record fixed requirements when the user gives a literal instruction.
8. That uncertain points go to the inbox, never silently into the spec.
9. That the plugin never commits or pushes.
10. The list of layers and areas in this blueprint.

### 3.10 `CLAUDE.md` / `AGENTS.md` reference

`init` adds exactly one short block (create the file if it does not exist; never duplicate the block; keep it idempotent):

```markdown
<!-- sdd-amber -->
This project uses sdd-amber. Before changing behavior, read `.amber/README.md` and follow it.
<!-- /sdd-amber -->
```

### 3.11 `amber.json`

```json
{
  "formatVersion": 1,
  "projectVersion": "1.2.0",
  "layers": ["design", "tech", "copy", "operations", "docs", "linting"],
  "testCommand": "npm test",
  "testRuleTagPattern": "\\[(?<rule>[a-z0-9-]+-F?\\d+)\\]",
  "models": { "extract": "haiku", "resolve": "sonnet", "review": "opus" }
}
```

`formatVersion` is used by `migrate`. `testRuleTagPattern` tells the scripts how tests reference rule IDs (default convention: the rule ID in square brackets in the test name, e.g. `test("[fees-3] half fee from July", …)`).

---

## 4. Plugin layout (the plugin repository itself)

Verify against the current docs (section 0). Expected layout:

```
sdd-amber/
├── .claude-plugin/
│   └── plugin.json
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
│   │   ├── skills-reference.md    ← every skill: purpose, when, inputs, outputs, example
│   │   ├── configuration.md       ← amber.json, models, permissions, hooks
│   │   ├── faq.md
│   │   └── troubleshooting.md
│   └── developer/
│       ├── index.md
│       ├── architecture.md
│       ├── blueprint-format.md    ← exact file formats, format version
│       ├── hooks.md
│       ├── scripts.md
│       ├── agents.md
│       ├── writing-presets.md
│       ├── testing.md
│       └── contributing.md
├── skills/
│   ├── init/SKILL.md
│   ├── presets/SKILL.md
│   ├── extract/SKILL.md
│   ├── resolve/SKILL.md
│   ├── status/SKILL.md
│   ├── review/SKILL.md
│   ├── release/SKILL.md
│   ├── migrate/SKILL.md
│   ├── prepare/SKILL.md
│   └── rebuild/SKILL.md
├── agents/
│   ├── amber-extractor.md
│   ├── amber-architect.md
│   ├── amber-test-writer.md
│   ├── amber-implementer.md
│   ├── amber-verifier.md
│   └── amber-reviewer.md
├── hooks/
│   └── hooks.json
├── scripts/                       ← deterministic helpers (see section 8)
├── templates/                     ← blueprint skeleton files used by init
├── presets/
│   ├── docs-split/
│   └── linting/
└── tests/                         ← tests for the scripts and hooks
```

Skills may reference their own supporting files (templates, checklists, examples) in their skill folder. Keep each `SKILL.md` focused; put long reference material in separate files the skill reads only when needed.

**Script language:** use one portable language for all scripts (suggestion: Python 3 standard library only, or Node.js without dependencies — decide, verify availability, and record the decision). Scripts must work on macOS, Linux and Windows (WSL at minimum). Every script prints human-readable output and supports `--json`.

---

## 5. Skills (complete list and specifications)

Every skill must: check that `.amber/` exists (except `init`) and point to `init` otherwise; read `.amber/README.md` first; follow the token economy; never perform git write operations; end with a short summary of what changed and what the next step is.

Skills are listed in the order a user typically meets them.

### 5.1 `init` — set up the blueprint

- Creates `.amber/` from `templates/` with all standard folders and files, `amber.json` (with `formatVersion`), an empty `inbox/`, and `behavior/overview.md` with placeholders.
- Asks (with Claude Code's interactive question tool, multiple choice) for a one-paragraph description of the project if it is new, and proposes initial areas.
- Detects the test command and stores it in `amber.json` (ask if unsure).
- Adds/updates the one-line reference block in `CLAUDE.md` and `AGENTS.md` (create them if missing; idempotent).
- If `.amber/` already exists: does not overwrite anything; reports what is missing and offers to add it.
- At the end, offers `presets` (and, for existing codebases, `extract`).

### 5.2 `presets` — install standard practices

- Lists available presets from three sources, in this order of precedence:
  1. user presets in `~/.amber/presets/`,
  2. team presets from an optional git repository configured in `amber.json` (`presetSources`), cloned read-only into a cache,
  3. built-in presets in `${CLAUDE_PLUGIN_ROOT}/presets/`.
- Shows them as a checkbox list (multi-select), with name, target layer, description, version and source.
- Installs selected presets into the target layer: writes/merges `spec.md`, creates a decision record "Adopted from preset `<name>` v`<version>`", and performs the preset's setup steps (if any) after confirmation.
- **Never overwrites a filled layer.** If the layer already has content, it writes the differences as a question into the inbox for `resolve`.
- Can be run any time, not only after `init`.

**Preset format:**

```
presets/<preset-name>/
├── preset.json        ← { "name", "layer", "version", "description", "variantOf"?, "setup"? }
├── spec.md            ← content for the target layer
└── files/             ← optional files to copy into the project (with confirmation)
```

**Built-in presets to ship now:**

1. **`docs-split`** (layer `docs`):
   - Documentation lives in `docs/`, split into `docs/developer/` (everything a developer needs to extend the software) and `docs/user/` (how to use it).
   - Each of the two folders has an `index.md` listing all its documents with one-line descriptions.
   - The root `README.md` stays short: what it is, installation, the main commands/usage, and links into `docs/` for everything deeper.
   - Docs are outputs: user docs are derived from `behavior/`, developer docs from `layers/tech` and the code. They are updated whenever behavior or architecture changes.
2. **`linting`** (layer `linting`):
   - Rules (language-independent): a linter and a formatter run after every file change; no warnings allowed; consistent formatting is enforced; tools are installed as project dev dependencies via the language's package manager (never globally); tool configuration lives in the project.
   - Current tools: chosen by detecting the project language (e.g. JS/TS: ESLint + Prettier; Python: Ruff (lint + format); Rust: Clippy + rustfmt; Go: golangci-lint + gofmt). Record the choice as a decision.
   - Setup: install the tools (with confirmation) and enable the plugin's `PostToolUse` lint hook for this project by setting `"lintOnEdit": true` and `"lintCommand"`/`"formatCommand"` in `amber.json`.
   - Heavy analysis tools (e.g. SonarQube) are not run on every edit; they belong to `review` or CI. Their findings may be put into the inbox.

Document in `docs/developer/writing-presets.md` how to create custom presets and variants (e.g. `docs-simple`, `linting-strict`, `linting-relaxed`).

### 5.3 `extract` — recover a blueprint from an existing project

Purpose: for projects that were developed without `sdd-amber`, reconstruct the blueprint **without inheriting accidental or bad choices**.

Sources, by reliability:
1. **The user's own past instructions** from Claude Code session history: `~/.claude/projects/<encoded-project-path>/*.jsonl`. Extract **only the user's messages** with a script (filter by role; never load whole transcripts, they contain large tool outputs). Literal instructions become candidate **fixed requirements**. Warn the user that Claude Code deletes old sessions after `cleanupPeriodDays` (default 30) and suggest raising that setting. Access to this folder outside the project requires the user's permission; explain that.
2. **Code comments and docstrings** — often explain intent and reasons.
3. **Interfaces and contracts** found in code: routes/OpenAPI, CLI definitions, file formats, external commands executed (search for process/exec/spawn/subprocess calls), environment variables, database schemas and migrations.
4. **Existing tests** — describe expected behavior.
5. **Config files** — linters, formatters, CI, Docker → `layers/linting`, `layers/operations`, `layers/tech`.
6. **The code itself** — for behavior that is not documented elsewhere.
7. **Git history** — low weight; use only commit messages that clearly state intent.

Procedure (must not overflow the context window):
1. A script inventories the repository (files, sizes, languages, likely areas by folder structure) and writes `inbox/extract-plan.md`: a list of chunks (per area or per folder) sized to fit a subagent comfortably.
2. The main skill proposes areas and confirms them with the user.
3. For each chunk, start an **`amber-extractor` subagent** (cheap model by default, configurable in `amber.json` → `models.extract`). Each subagent reads only its chunk and writes its findings to `inbox/extract-<chunk>.md`. Run chunks in parallel where possible. The main context only reads the summaries.
4. Every extracted rule must be classified:
   - **intended** (evidence: user instruction, comment, test, documentation),
   - **unclear** (plausible but no evidence),
   - **suspicious** (looks accidental, a workaround or a bug).
   Include the evidence (file and line, or session date).
5. Nothing is written into `spec.md` directly. Everything goes to the inbox; `resolve` turns it into questions and, after the user answers, into specs and decisions.
6. Propose behavior tests for important intended rules (especially golden files for interfaces).

`extract` can also be run partially (one area) or incrementally later.

### 5.4 `resolve` — process the inbox

- Reads all inbox files, de-duplicates, groups by area, and writes `inbox/questions.md`: numbered questions, each with context, evidence, options and a suggested answer. Uses the interactive question tool for quick multiple-choice questions where suitable; long or nuanced questions go into `questions.md` for inline answers.
- Second pass (after the user answered): applies the answers — updates `spec.md` files, creates/supersedes decision records, marks fixed requirements, updates `overview.md` and indexes — and archives processed inbox items to `inbox/archive/<date>/`.
- Also handles: human notes, `review` findings, rebuild assumptions and verification reports, preset conflicts, migration notes.
- Goal: an empty inbox ("everything resolved"). `prepare` refuses to continue while the inbox is not empty (it can be overridden explicitly).

### 5.5 `status` — show where things stand

Runs a script only (no model reasoning needed), and prints per area: number of rules by status (`planned`, `implemented`, `shortcut`, `removed`), rules without a test, tests referencing unknown rule IDs, rules marked `implemented` whose tests fail (if the test command can produce per-test results), open inbox items, superseded decisions still referenced by specs, and format version. Supports `--area <name>`.

### 5.6 `review` — quality review

- Runs the **`amber-reviewer` subagent**: fresh context, **read-only tools**, configurable model (ideally different from the model that wrote the code).
- Checks: compliance with `layers/tech` decisions and fixed requirements, readability, security issues, error handling, consistency with specs, spec quality (litmus test violations, rules without examples), linting/static analysis results (including heavy tools like SonarQube if configured).
- Also runs the deterministic hard checks (section 8) that apply outside a rebuild: API contract diff, golden files, rules without tests.
- Writes the report to `inbox/review-<date>.md`. It never changes code or specs; `resolve` does that after the user decides.
- Recommended after a feature is finished or before a release; not after every small change.

### 5.7 `release` — version and changelog

- Determines changes since the last release from the blueprint: rules that became `implemented`/`removed` and decisions created since the last version.
- Proposes the next version (semantic versioning: new rules → minor, fixes → patch, broken contracts in `api/` or `integrations/` → major) and asks the user to confirm or change it.
- Writes the new section to `CHANGELOG.md` in the project root following *Keep a Changelog* (Added / Changed / Deprecated / Removed / Fixed / Security), fills the `Since`/`Version` fields of the affected rules and decisions, updates `projectVersion` in `amber.json`.
- Does not bump version numbers in project files unless the user confirms. Does not create tags or commits.
- `CHANGELOG.md` lives outside `.amber/` and is never used as a source (stated in `.amber/README.md`).

### 5.8 `migrate` — upgrade the blueprint format

- Compares `amber.json.formatVersion` with the plugin's current format version and applies migration steps (scripted where possible). Reports changes; writes anything ambiguous to the inbox.
- Every skill checks the format version at start and suggests `migrate` if outdated.

### 5.9 `prepare` — prepare a rebuild (interactive)

Asks the user, using the interactive multiple-choice question tool (checkboxes), and writes the answers to `.amber/rebuild.md`:

1. **Inbox check:** if not empty, recommend running `resolve` first.
2. **Layers:** for each layer, *keep* or *free*.
3. **Models per phase** (`architect`, `tests`, `implement`, `verify`, `review`), e.g. `architect: opus`, `tests: sonnet`, `implement: sonnet`, `review: opus`. Offer the currently available model aliases; the expensive model is recommended for architecture only.
4. **Old code:** may it be used as *reference only* (default), or not at all? It may never be used as a template.
5. **Target location:** new directory (recommended) or branch-like separate folder in the same repo. Never overwrite the old code in place.
6. **Build order** of areas: proposes an order based on dependencies (e.g. `data` and areas others depend on first); the user can change it.
7. **Pause after architecture** for human review: yes/no (recommended yes for the first rebuild).
8. **Run review at the end:** yes/no, and with which model.

`rebuild.md` format:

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
tests:     sonnet
implement: sonnet
verify:    sonnet
review:    opus

## Options
old-code:              reference-only
target:                ../my-project-rebuild
pause-after-architect: yes
review-at-end:         yes

## Build order
1. data
2. members
3. fees
4. events
5. api
6. integrations
```

### 5.10 `rebuild` — rebuild the software from the blueprint

Starts by running scripts, then proceeds in fixed phases. The user is **not** asked questions during the run, except at the optional pause after architecture.

**Phase 0 — Setup (scripts):**
- `apply-models` reads `rebuild.md` and makes the configured model available per phase (see section 8.3).
- `progress` generates `.amber/rebuild-progress.md` from the blueprint: every rule ID of every area (including fixed requirements, `api/` contract items, golden files, and layer rules for layers set to *keep*), each with an empty checkbox. Because a script generates it, nothing can be forgotten. If the run is interrupted, `rebuild` resumes at the first unchecked item.

**Phase 1 — Architecture** (`amber-architect`, model `architect`):
- Reads `overview.md`, all specs (not decision histories unless needed), the layers set to *keep*, and — only as reference — the old code if allowed.
- Decides language, frameworks, structure, area-to-module mapping, data storage and migration of existing data, tools for linting (if the language changes).
- Writes everything into the **new** blueprint's `layers/tech` as decision records. The new software is documented from day one.
- If `pause-after-architect: yes`, stop and present a summary; continue after the user confirms.

**Phase 2 — Tests red** (`amber-test-writer`, model `tests`), per area in build order:
- Writes behavior tests from the spec, each tagged with its rule ID; golden-file tests for contracts.
- Runs them: **all must fail** (red). A test that passes without code is invalid and must be fixed.
- `fingerprint` script stores a hash of all test files after the red phase.

**Phase 3 — Code green** (`amber-implementer`, model `implement`), per area:
- Implements until the area's tests pass. **Must not modify test files.** This is enforced by a `PreToolUse` hook that blocks writes to test paths while `.amber/.lock-tests` exists (created after phase 2, removed after phase 3). If the implementer believes a test is wrong, it writes an inbox item and moves on.
- A rule's checkbox in `rebuild-progress.md` is ticked **only by the `progress` script** when the test tagged with that rule ID passes — never by the model.

**Phase 4 — Refactor:** clean up with all tests green; linting rules applied; no test changes.

**Phase 5 — Verification (hard checks, scripts + `amber-verifier`):**
- every rule has a passing test (`progress --verify`),
- test fingerprint unchanged since phase 2 (`fingerprint --verify`); any change is an alarm,
- API contract diff: `openapi.yaml` vs. the API the new software actually exposes,
- golden files: old example inputs produce byte-identical outputs,
- fixed requirements checked one by one,
- things scripts can't check (design, copy) are checked by the `amber-verifier` subagent (fresh context, read-only) against the layers set to *keep*.
- Result goes to `inbox/rebuild-report-<date>.md`. The rebuild is **not finished** while any check fails, regardless of what the model claims.

**Phase 6 — Review** (optional, `review` skill with model `review`).

**Phase 7 — Documentation:** generate `docs/` and the root `README.md` according to `layers/docs`; record assumptions made during the rebuild in the inbox for `resolve`.

The new project gets its own `.amber/` (copied blueprint plus the new `layers/tech` decisions), so it can be maintained and rebuilt again later.

---

## 6. Hooks and continuous operation

### 6.1 Installation scope

Plugins may be installed for the user (all projects) or per project. Therefore **every hook must be a no-op unless `.amber/` exists in the project root** (exit immediately and silently). Document this in `docs/user/configuration.md`.

### 6.2 Feature workflow during normal development (enforced by `.amber/README.md` + hooks)

When the user asks for a feature (e.g. "add a family discount"), Claude:
1. reads `overview.md`, routes to the area(s),
2. writes the new rules into `spec.md` with status `planned` (and a decision record if a choice is involved; literal user instructions become fixed requirements),
3. writes the tests (red),
4. implements the code (green),
5. sets the rules to `implemented` (only if their tests pass),
6. updates docs per `layers/docs` if behavior changed.

### 6.3 `Stop` hook — "did the blueprint keep up?"

Runs when Claude is about to finish a turn. Script logic:
- If `stop_hook_active` is true in the hook input → allow stop (prevents loops).
- Using read-only git (`git diff --name-only` against `HEAD`, plus untracked files), detect changed source files. Map them to areas (by matching folder names or a mapping in `amber.json` → `areaPaths`).
- If source files of an area changed but nothing in `.amber/behavior/<area>/` (or any `.amber/` file) changed → block once with feedback: *"You changed code in `<area>` but not its blueprint. Check whether `spec.md`/decisions need an update. If behavior did not change (pure refactoring), say 'Blueprint unchanged: <reason>' and finish."*
- If rules with status `planned` exist whose tagged tests are not green → feedback: the feature is not finished.
- Must be fast (< 1–2 s typically) and never call a model.

### 6.4 `PostToolUse` hook — linting on edit

Active only if `amber.json.lintOnEdit` is true (set by the `linting` preset). After `Write`/`Edit` of a source file, run the configured formatter and linter on the changed file only; return errors to Claude so it fixes them immediately.

### 6.5 `PreToolUse` hook — test protection

Blocks `Write`/`Edit` (and shell redirection into test paths where detectable) on test files while `.amber/.lock-tests` exists. Used in rebuild phase 3/4; can also be used manually.

### 6.6 Optional `SessionStart` hook

If `.amber/` exists: print a one-line reminder (number of open inbox items, number of `planned` rules, format version warning). Keep it to one line to save tokens.

---

## 7. Phases and lifecycle (must be explained in `docs/user/phases.md` with ASCII diagrams)

```
                  ┌──────────────────────────────────────────────┐
 NEW PROJECT      │ init → presets → (develop)                   │
                  └──────────────────────────────────────────────┘
                  ┌──────────────────────────────────────────────┐
 EXISTING PROJECT │ init → presets → extract → resolve → (develop)│
                  └──────────────────────────────────────────────┘
                  ┌──────────────────────────────────────────────┐
 DAILY            │ ask for a feature                            │
 DEVELOPMENT      │   → spec (planned) → tests red → code green  │
                  │   → implemented     [Stop hook watches]      │
                  │ status (any time)   review (after features)  │
                  │ notes → inbox → resolve                      │
                  │ release (when shipping)                      │
                  └──────────────────────────────────────────────┘
                  ┌──────────────────────────────────────────────┐
 REBUILD          │ resolve (inbox empty) → prepare → rebuild:   │
                  │  0 setup → 1 architecture → [pause?]         │
                  │  → 2 tests red → 3 code green → 4 refactor   │
                  │  → 5 hard checks → 6 review → 7 docs         │
                  │  → resolve (assumptions & findings)          │
                  └──────────────────────────────────────────────┘
 MAINTENANCE: migrate (after plugin updates that change the format)
```

The user documentation must make it obvious **which skill to run when**, with a decision table like:

| Situation | Run |
|---|---|
| Starting a brand-new project | `init`, then `presets` |
| Adopting sdd-amber in an existing project | `init`, `presets`, `extract`, `resolve` |
| Adding a feature | just ask Claude normally |
| Want to change a rule or add a requirement deliberately | write a note into `.amber/inbox/`, then `resolve` |
| "Where are we?" | `status` |
| Feature finished / before shipping | `review`, then `resolve` |
| Shipping a version | `release` |
| Plugin updated, warning about format | `migrate` |
| Rebuild with a better model | `resolve`, `prepare`, `rebuild` |

---

## 8. Scripts (deterministic helpers in `scripts/`)

All scripts: no network access, no git write operations, `--json` output option, clear exit codes, unit-tested in `tests/`.

### 8.1 Blueprint parsing
A shared module that parses `spec.md` rule tables, decision records and indexes, and validates them (unique IDs, valid statuses, bidirectional supersede links, referenced decisions exist). Exposed as `validate`.

### 8.2 Scripts list
- `inventory` — repository inventory and chunk plan for `extract`.
- `history-extract` — extracts only user messages from Claude Code session JSONL files for the current project.
- `validate` — blueprint consistency check.
- `status` — section 5.5.
- `progress` — generate / update / verify `rebuild-progress.md` (ticks only on passing tagged tests).
- `fingerprint` — store / verify hashes of test files.
- `api-diff` — compare `openapi.yaml` with the implemented API (strategy depends on stack; at minimum compare against an exported spec or a route listing; document limitations).
- `golden` — run golden-file comparisons.
- `stop-check` — logic of the Stop hook.
- `lint-on-edit` — logic of the PostToolUse hook.
- `test-guard` — logic of the PreToolUse hook.
- `apply-models` — section 8.3.
- `changelog` — collect changes since the last version for `release`.
- `migrate` — format migrations.

All skills call scripts via `${CLAUDE_PLUGIN_ROOT}/scripts/...`. Document in `docs/user/configuration.md` that Claude Code will ask for permission the first time and how to allow these scripts permanently.

### 8.3 Model selection (central, not hardcoded)

The single source of truth for rebuild models is `.amber/rebuild.md`; for other skills it is `amber.json.models`.
- **Preferred:** if Claude Code supports overriding a subagent's model at invocation time (verify in section 0), the skills pass the configured model when invoking the subagent.
- **Fallback:** `apply-models` generates project-scoped copies of the plugin's agents in the project's `.claude/agents/` (named `amber-*.md`) with the configured `model:` value, and removes them after the rebuild. Never modify files inside the installed plugin directory.
- The plugin's own agent files use `model: inherit` as default.

---

## 9. Subagents (`agents/`)

| Agent | Tools | Default model | Purpose |
|---|---|---|---|
| `amber-extractor` | read-only + script execution | cheap (e.g. haiku) | analyze one chunk for `extract`, write findings to inbox |
| `amber-architect` | read + write in target `.amber/` only | strong (e.g. opus) | rebuild phase 1 |
| `amber-test-writer` | read, write tests, run tests | sonnet | rebuild phase 2 |
| `amber-implementer` | read, write source, run tests; **no test writes** | sonnet | rebuild phases 3–4 |
| `amber-verifier` | read-only + scripts | sonnet | rebuild phase 5 (non-scriptable checks) |
| `amber-reviewer` | read-only + scripts | strong, ideally different from the implementer | `review` |

Each agent prompt states: its single responsibility, what it may read, what it may write, where its output goes (usually the inbox), the litmus test, and that it must never perform git write operations.

---

## 10. Quality requirements for the plugin itself

- **Tests** for all scripts and hooks (including: stop hook loop prevention, no-op without `.amber/`, test-guard blocking, progress ticking only on green tests, supersede validation).
- **A small example project** under `examples/club-manager/` (members, fees, events) with a complete `.amber/` blueprint, used in tests and in the documentation.
- **Idempotency:** running `init` or `presets` twice changes nothing.
- **Safety:** never delete user files; destructive steps (overwriting, removing generated agents) are explicit and reported. No git write operations anywhere.
- **Token economy** checked in reviews: skills must not read whole folders when an index suffices.

---

## 11. Documentation requirements (very important)

Write the documentation as carefully as the code. Follow the `docs-split` preset for the plugin itself.

1. **Root `README.md`** — short: one paragraph on what sdd-amber is and the problem it solves; installation; a 5-line quick start for a new and for an existing project; the list of skills with one line each; links to `docs/user/index.md` and `docs/developer/index.md`.
2. **`docs/user/`** — written for someone who has never heard of spec-driven development:
   - `concepts.md`: what/why vs. how, the litmus test, areas, layers, rules and IDs, statuses, fixed requirements, decisions and superseding, inbox, precedence. Use the club-manager example throughout.
   - `phases.md`: the lifecycle diagram from section 7 and the "which skill when" table, with one detailed walkthrough per phase.
   - one workflow file each for new project, existing project, daily development, rebuild — step by step, with example prompts the user types and what they will see.
   - `skills-reference.md`: for every skill: purpose, when to use, prerequisites, what it reads, what it writes, interaction (questions it asks), example, common mistakes.
   - `presets.md`: built-in presets, user presets in `~/.amber/presets`, team presets, conflicts.
   - `configuration.md`: `amber.json`, models and cost considerations, install scope, permissions, hooks, raising `cleanupPeriodDays`.
   - `faq.md` and `troubleshooting.md` (e.g. "the Stop hook keeps nagging during a refactoring", "extract finds too much", "a test was changed during rebuild").
3. **`docs/developer/`** — architecture, exact blueprint file formats and format versioning, how hooks/scripts/agents interact, how to write presets, how to test, how to contribute.
4. Each `index.md` lists all documents of its folder with one-line descriptions.
5. Use ASCII diagrams and concrete examples; keep sentences short; no marketing language.

---

## 12. Deliverables and order of work

1. Verify the plugin format (section 0); report deviations.
2. Write the plugin's own `.amber/` blueprint (section 2, step 1) and show it to me.
3. Implement templates, scripts (with tests), hooks, agents, skills, presets.
4. Build the example project.
5. Write the documentation.
6. Run all tests; run `validate` and `status` on the plugin's own blueprint and on the example project.
7. Give me a short summary: what was built, any deviations from this document (with their decision IDs), open questions (as an inbox file), and how to install the plugin locally for testing.

**Do not commit or push anything. I will review and commit myself.**