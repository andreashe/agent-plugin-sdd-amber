# Build plan: `sdd-amber` plugin

Source of truth: `build-instructions-v2.md` (revision 2, 2609 lines). This file tracks the build.
Each block is executed by a **fresh subagent**. The main conversation only orchestrates, reviews results and updates this file.

## Model choice for subagents

| Blocks | Model | Why |
|---|---|---|
| B08 (rebuild state machine + run engine + `progress.json`) | **opus** | User decision: deep reasoning pays off for the state machine and its gates. |
| B11 (guard hook `hook pre-tool`, policies A–D, Bash detection) | **opus** | User decision: security-relevant, many edge cases. |
| B07 (architecture comparison: `arch` CLI, rubric, architect skill, architect/judge agents) | **opus** | User decision: scoring, metrics and tie-break logic. |
| All other blocks | **sonnet** | User decision: default for subagents. |

The orchestrating main conversation runs on Opus 5.5. This model choice concerns only the *build* of the plugin; it is unrelated to the plugin's own runtime model configuration (`amber.json` → `models`).

## Rules for every block (given to each subagent)

1. Read only the sections of `build-instructions-v2.md` listed for the block (line ranges below) plus anything they reference. Section 0.1 (lines 19–68) is always relevant background.
2. **Never perform git write operations** (`add`, `commit`, `push`, `tag`, `stash`, `checkout`, `reset`, `clone`, `fetch`, `pull`, …). Read-only git is allowed.
3. All files, code, comments and messages in English.
4. Python 3.9+ standard library only, no installs. On this machine `python` / `py -3` exist, `python3` does not.
5. Tests: `unittest`, run via `python tests/run.py` (writes JUnit XML). Test names carry the rule ID of the plugin's own blueprint in brackets, e.g. `test_[cli-validate-3]...` per the tag convention in `.amber/README.md` (after B02 exists).
6. Small ambiguous choices: decide and record a decision record in `.amber/` (numbering continues at `D00042`; once the CLI exists, use `sdd-amber decision new`). Expensive ambiguities: stop and report them as an open point instead of guessing.
7. Do not touch files owned by other blocks except where the block says so. Subagents do not edit this plan; the orchestrator updates status and the block log.
8. End with the standard result: `RESULT: ok | partial | blocked`, files written (folders are enough), counts (tests passing), open points.

## Section map of build-instructions-v2.md

| Section | Lines |
|---|---|
| 0 Before you start / 0.1 facts / 0.2 verify / 0.3 platforms | 11–92 |
| 1 Purpose, principles, terms | 95–138 |
| 2 Bootstrap | 142–154 |
| 3 `.amber/` structure (3.0 247, 3.3 291, 3.4 375, 3.5 425, 3.7 459, 3.8 470, 3.8.1 581, 3.9 654, 3.10 695, 3.11 719, 3.12 796, 3.13 802, 3.14 807, 3.14.1 876) | 158–967 |
| 4 Plugin layout, manifest, language, launcher | 971–1122 |
| 5 Skills (5.0 1128, 5.1 1181, 5.2 1193, 5.3 1251, 5.4 1292, 5.5 1334, 5.6 1350, 5.7 1359, 5.8 1373, 5.9 1382, 5.10 1462, 5.11 1568, 5.12 1584) | 1126–1601 |
| 6 Hooks (6.1 1607, 6.2 1618, 6.2.1 1637, 6.2.2 1655, 6.3 1743, 6.4 1773, 6.5 1789, 6.6 1826, 6.7 1834) | 1605–1859 |
| 7 Phases and lifecycle | 1863–1913 |
| 8 CLI (8.1 1928, 8.2 1952, 8.3 1961, 8.4 1973, 8.5 2067, 8.6 2077, 8.6.1 2147) | 1917–2256 |
| 9 Subagents | 2260–2289 |
| 10 Quality requirements | 2293–2328 |
| 11 Documentation (11.1 AgentCore 2363) | 2332–2410 |
| 12 Deliverables and order | 2414–2424 |
| Appendix A seed decisions | 2428–2474 |
| 13 Revision notes (information only) | 2478–2609 |

## Blocks

Order follows section 12. A block starts only after the blocks it depends on are done.

| # | Block | Spec sections | Depends on | Model | Status |
|---|---|---|---|---|---|
| B01 | **Verify platform facts** V1–V9 against current docs (code.claude.com, docs.claude.com, AWS AgentCore docs). Write results to `docs/developer/architecture.md` → "Verified platform facts"; V9 notes to `docs/integration/agentcore/README.md` → "Verified on 2026-12-21". List deviations for decision records. | 0, 4.2, 4.4, 8.6, 11.1 | — | sonnet | done |
| B02 | **Plugin's own `.amber/` blueprint by hand** (bootstrap step 1): `amber.json`, `.gitignore`, rulebook `README.md`, `overview.md`, areas `init presets extract resolve status review release migrate rebuild-config rebuild architect implement hooks data api integrations`, layers `design tech copy operations docs linting`, seed decisions D00001–D00041 (+ deviations from B01 from D00042), decision indexes, `inbox/requests.md` template. All rules `planned`. | 1, 2, 3 (all), 4, 5, 6, 8, 9, App. A | B01 | sonnet | done |
| — | **STOP: user reviews the blueprint** (section 2: "Show me the blueprint from step 1 for review before starting step 2"). | | B02 | — | waiting for user |
| B03 | **Templates and manifest**: `templates/blueprint/` (skeleton of `.amber/`, rulebook with managed/generated blocks, spec/decision/event/requests templates), `templates/schemas/*.schema.json` (all schemas of 8.6), `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` (per V5). | 3, 4.1, 4.2, 8.6 | review | sonnet | todo |
| B04 | **CLI core** in `scripts/sdd_amber/`: blueprint parser (amber.json, overview, spec tables incl. Rationale, decisions, inbox headers, questions, events), atomic writes, exit codes, JSON error docs, `validate`, `index`, `decision new/show/renumber`, `rules promote` (precise + coarse test mode, JUnit), `status` (+ `--json`, `--write`, `status.json`), `trust`, `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `log.jsonl`; `tests/run.py` with JUnit output; unit tests. | 3, 8.1–8.4, 8.6, 10 | B03 | sonnet | todo |
| B05 | **Inbox, audit, machine interface**: `inbox status/answer/add/number/take-requests/archive`, `inbox/status.json`, `audit new/show/status` (atomic requirements, wording checks, line refs, computed status), `audit/index.json`/`index.md`, `get <ref>`, `export`, last-run files; tests. | 3.8, 3.8.1, 3.14, 3.14.1, 8.4, 8.6, 10 | B04 | sonnet | todo |
| B06 | **Remaining helper subcommands**: `inventory` (chunking, exclusions, incremental, `--mark`, `--summary`), `history-extract` (defensive, masking), `presets list/install`, `changelog` (+ `--apply`), `migrate` (framework, backup, dry-run, managed block update, v0 fixture), `fingerprint`, `progress` (rebuild-progress.md), `api-diff`, `golden`, `lock-tests`; tests. | 3.5, 5.2, 5.3, 5.7, 5.8, 8.4, 10 | B05 | sonnet | todo |
| B07 | **Architecture comparison**: `arch new/metrics/score/record/status` (variant validation, knock-out K1, metrics, cycles, layer violations, scenario counts, score-file validation with cited names, weighted scores, agreement, 3rd pass, tie-breaks, decision + supersede links, `architecture` audit event), `skills/architect/SKILL.md`, `skills/architect/rubric.md`, `agents/amber-architect.md`, `agents/amber-judge.md`; tests. | 5.11, 6.2.2, 3.14, 8.4, 9, 10 | B06 | **opus** | todo |
| B08 | **Rebuild state machine + run engine**: `rebuild config [--from]`, `rebuild scaffold`, `rebuild next/advance/status/pause/resume/clean`, all gates of 5.10.2 (canary, red proof, green, fingerprint, protected hashes, verify report, three results, repair), blocked/attempts, resume, `rebuild-state.json`, shared `progress.json` writer (phases, steps, durations excluding pauses, estimate, history, stalled, omitted rules), `rebuild` audit event; tests. Engine designed so `implement` (B09) reuses it. | 5.9, 5.10, 8.4, 8.6, 8.6.1, 10 | B07 | **opus** | todo |
| B09 | **Implement run**: `implement start/next/advance/status/pause/resume/abort` on the B08 engine (preconditions, per-area red/green/promote, docs step, blocked areas, assumptions, lock entries); tests. | 5.12, 8.4, 8.6.1, 10 | B08 | sonnet | todo |
| B10 | **Launcher and hooks except guard**: `bin/sdd-amber` (POSIX), `bin/sdd-amber.cmd`, interpreter detection, fast paths; `hooks/hooks.json`; `hook session-start`, `hook post-edit` (edit log, inbox status, lint-on-edit with trust, loop protection, output limit), `hook stop` (all 9 steps, run-in-progress logic); tests incl. launcher without Python, never exit code 2. | 4.4, 6.1–6.4, 6.6, 6.7, 10 | B09 | sonnet | todo |
| B11 | **Guard hook** `hook pre-tool`: policies A–D, `agent_type` both forms, Windows paths, canary, `.lock-tests` semantics, old-code read rules, Bash best-effort detection (git writes, writing constructs, source path); tests. | 6.5, 5.10.3, 10 | B10 | **opus** | todo |
| B12 | **Agents** (remaining 6: extractor, resolver, test-writer, implementer, verifier, reviewer) and **skills part 1**: `init`, `presets`, `extract`, `resolve`, `status`, `review` (+ review checklist), with `--answers` schemas. | 5.0–5.6, 9 | B11 | sonnet | todo |
| B13 | **Skills part 2**: `release`, `migrate`, `rebuild-config`, `rebuild` (short loop + `phases/*.md`), `implement` (short loop); `--answers` schemas. | 5.0, 5.7–5.10, 5.12 | B12 | sonnet | todo |
| B14 | **Built-in presets** `presets/docs-split/`, `presets/linting/` (with `setup.<language>.json`). | 5.2 | B13 | sonnet | todo |
| B15 | **Example project** `examples/club-manager/` (members, fees, events; complete `.amber/` incl. audit, decisions, golden case, questions; small source, tagged tests with JUnit report); `sdd-amber validate`/`status` clean on it. | 10, 3 | B14 | sonnet | todo |
| B16 | **User docs** `docs/user/*` and root `README.md`, `CHANGELOG.md`. | 7, 11 (1, 2, 5, 6) | B15 | sonnet | todo |
| B17 | **Developer docs** `docs/developer/*` (merge with B01's verified facts). | 11 (4) | B15 | sonnet | todo |
| B18 | **Integration docs** `docs/integration/*` + `examples/` scripts (sh + jq, Python) + tests that run them against a copy of `examples/club-manager`. | 8.6, 11 (3) | B15 | sonnet | todo |
| B19 | **AgentCore reference integration** `docs/integration/agentcore/*` incl. offline tests. | 11.1, 0.2 V9 | B18 | sonnet | todo |
| B20 | **Final verification and dogfooding**: full test run, `claude plugin validate . --strict`, `sdd-amber validate`/`status` on own blueprint and example, `rules promote` for the plugin's own rules (bootstrap step 2), `claude --plugin-dir .` + `init` in a scratch dir, size limits (SKILL.md < 200, agents < 150, rulebook < 150), open questions to `.amber/inbox/`. | 2, 10, 12 | B16–B19 | sonnet | todo |

B16, B17 and B18 touch disjoint folders and may run in parallel.

## Block log

(Orchestrator notes per finished block: result, deviations, decision IDs, open points.)

### B01 — done
- 30 items: 24 hold, 4 differ (V6 transcripts, V9 `setting_sources`, V9 Python >=3.10 for AgentCore, V9 ARM64/CLI-first), 2 undocumented (V4 bin/ in subagents + Windows, V7 single minimum version).
- `agent_type` is namespaced (`sdd-amber:amber-x`) and also set for `--agent` main threads: guard uses `agent_id` presence to detect a subagent (B11).
- Headless `claude -p "/sdd-amber:x" --output-format json` works; never `--bare` (skips plugin hooks).
- Marketplace needs `description` for `--strict`; `engines` validates.
- Orchestrator decision: minimum Claude Code version = 2.1.353 (tested; earlier introduction versions not findable). Record as decision in B02.
- Open for user at the end: `bin/sdd-amber` needs the exec bit in git (`git update-index --chmod=+x bin/sdd-amber`), a git write the user does.
- Proposals for decisions D00042+: `.state-build/B01-deviations.md` (scratch folder, delete after build).

### B02 — done (waiting for user review)
- 603 rules (all planned), 50 fixed requirements, 58 decisions (D00001–D00041 seed, D00042–D00056 = B01 P1–P15, D00057 areaPaths mapping, D00058 docs/linting layers from presets). Rulebook 93 lines; largest spec data 143 lines.
- Module mapping (D00057, later blocks follow it): skill areas `skills/<name>/**` + `scripts/sdd_amber/<module>/**` with modules init, presets, extract, inbox + audit (resolve), status, review, release, migrate, rebuild_config, rebuild, runs (shared engine, rebuild area), implement, arch; hooks → `scripts/sdd_amber/hooks/**`, `hooks/**`, `bin/**`; data → `scripts/sdd_amber/blueprint/**`, `templates/blueprint/**`; api → `scripts/sdd_amber/cli/**`, `scripts/sdd_amber/machine/**`, `templates/schemas/**`; integrations → `scripts/sdd_amber/platform/**`, `.claude-plugin/**`.
- Hand-written generated formats (decisions/index.md, README generated block): B04's `sdd-amber index` must reproduce or regenerate them.
- No audit events yet: created in B20 with `sdd-amber audit new`.
- Open: root CLAUDE.md may warn under `plugin validate --strict` (check B20); Stop step 2 ambiguity (stricter reading taken); nextAction priority unspecified; Ruff proposed for linting.
