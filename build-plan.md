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
| — | **STOP: user reviews the blueprint** (section 2: "Show me the blueprint from step 1 for review before starting step 2"). | | B02 | — | done (user: continue) |
| B03 | **Templates and manifest**: `templates/blueprint/` (skeleton of `.amber/`, rulebook with managed/generated blocks, spec/decision/event/requests templates), `templates/schemas/*.schema.json` (all schemas of 8.6), `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` (per V5). | 3, 4.1, 4.2, 8.6 | review | sonnet | done |
| B04 | **CLI core** in `scripts/sdd_amber/`: blueprint parser (amber.json, overview, spec tables incl. Rationale, decisions, inbox headers, questions, events), atomic writes, exit codes, JSON error docs, `validate`, `index`, `decision new/show/renumber`, `rules promote` (precise + coarse test mode, JUnit), `status` (+ `--json`, `--write`, `status.json`), `trust`, `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `log.jsonl`; `tests/run.py` with JUnit output; unit tests. | 3, 8.1–8.4, 8.6, 10 | B03 | sonnet | done |
| B05 | **Inbox, audit, machine interface**: `inbox status/answer/add/number/take-requests/archive`, `inbox/status.json`, `audit new/show/status` (atomic requirements, wording checks, line refs, computed status), `audit/index.json`/`index.md`, `get <ref>`, `export`, last-run files; tests. | 3.8, 3.8.1, 3.14, 3.14.1, 8.4, 8.6, 10 | B04 | sonnet | done |
| B06 | **Remaining helper subcommands**: `inventory` (chunking, exclusions, incremental, `--mark`, `--summary`), `history-extract` (defensive, masking), `presets list/install`, `changelog` (+ `--apply`), `migrate` (framework, backup, dry-run, managed block update, v0 fixture), `fingerprint`, `progress` (rebuild-progress.md), `api-diff`, `golden`, `lock-tests`; tests. | 3.5, 5.2, 5.3, 5.7, 5.8, 8.4, 10 | B05 | sonnet | done |
| B07 | **Architecture comparison**: `arch new/metrics/score/record/status` (variant validation, knock-out K1, metrics, cycles, layer violations, scenario counts, score-file validation with cited names, weighted scores, agreement, 3rd pass, tie-breaks, decision + supersede links, `architecture` audit event), `skills/architect/SKILL.md`, `skills/architect/rubric.md`, `agents/amber-architect.md`, `agents/amber-judge.md`; tests. | 5.11, 6.2.2, 3.14, 8.4, 9, 10 | B06 | **opus** | done |
| B08 | **Rebuild state machine + run engine**: `rebuild config [--from]`, `rebuild scaffold`, `rebuild next/advance/status/pause/resume/clean`, all gates of 5.10.2 (canary, red proof, green, fingerprint, protected hashes, verify report, three results, repair), blocked/attempts, resume, `rebuild-state.json`, shared `progress.json` writer (phases, steps, durations excluding pauses, estimate, history, stalled, omitted rules), `rebuild` audit event; tests. Engine designed so `implement` (B09) reuses it. | 5.9, 5.10, 8.4, 8.6, 8.6.1, 10 | B07 | **opus** | done |
| B09 | **Implement run**: `implement start/next/advance/status/pause/resume/abort` on the B08 engine (preconditions, per-area red/green/promote, docs step, blocked areas, assumptions, lock entries); tests. | 5.12, 8.4, 8.6.1, 10 | B08 | sonnet | done |
| B10 | **Launcher and hooks except guard**: `bin/sdd-amber` (POSIX), `bin/sdd-amber.cmd`, interpreter detection, fast paths; `hooks/hooks.json`; `hook session-start`, `hook post-edit` (edit log, inbox status, lint-on-edit with trust, loop protection, output limit), `hook stop` (all 9 steps, run-in-progress logic); tests incl. launcher without Python, never exit code 2. | 4.4, 6.1–6.4, 6.6, 6.7, 10 | B09 | sonnet | done |
| B11 | **Guard hook** `hook pre-tool`: policies A–D, `agent_type` both forms, Windows paths, canary, `.lock-tests` semantics, old-code read rules, Bash best-effort detection (git writes, writing constructs, source path); tests. | 6.5, 5.10.3, 10 | B10 | **opus** | done |
| B12 | **Agents** (remaining 6: extractor, resolver, test-writer, implementer, verifier, reviewer) and **skills part 1**: `init`, `presets`, `extract`, `resolve`, `status`, `review` (+ review checklist), with `--answers` schemas. | 5.0–5.6, 9 | B11 | sonnet | done |
| B13 | **Skills part 2**: `release`, `migrate`, `rebuild-config`, `rebuild` (short loop + `phases/*.md`), `implement` (short loop); `--answers` schemas. | 5.0, 5.7–5.10, 5.12 | B12 | sonnet | done |
| B12b | **Fix**: guard exception for `.amber/.state/audit-draft-source.md` and resolver work files in `.amber/.state/work/**` (instead of `inbox/archive/work/`, which 3.8 says is never read). | 3.8, 6.5, 8.4 | B12 | sonnet | done |
| B14 | **Built-in presets** `presets/docs-split/`, `presets/linting/` (with `setup.<language>.json`). | 5.2 | B13 | sonnet | done |
| B15 | **Example project** `examples/club-manager/` (members, fees, events; complete `.amber/` incl. audit, decisions, golden case, questions; small source, tagged tests with JUnit report); `sdd-amber validate`/`status` clean on it. | 10, 3 | B14 | sonnet | done |
| B16 | **User docs** `docs/user/*` and root `README.md`, `CHANGELOG.md`. | 7, 11 (1, 2, 5, 6) | B15 | sonnet | done |
| B17 | **Developer docs** `docs/developer/*` (merge with B01's verified facts). | 11 (4) | B15 | sonnet | done |
| B18 | **Integration docs** `docs/integration/*` + `examples/` scripts (sh + jq, Python) + tests that run them against a copy of `examples/club-manager`. | 8.6, 11 (3) | B15 | sonnet | done |
| B19 | **AgentCore reference integration** `docs/integration/agentcore/*` incl. offline tests. | 11.1, 0.2 V9 | B18 | sonnet | done |
| B20 | **Final verification and dogfooding**: full test run, `claude plugin validate . --strict`, `sdd-amber validate`/`status` on own blueprint and example, `rules promote` for the plugin's own rules (bootstrap step 2), `claude --plugin-dir .` + `init` in a scratch dir, size limits (SKILL.md < 200, agents < 150, rulebook < 150), open questions to `.amber/inbox/`. | 2, 10, 12 | B16–B19 | sonnet | done |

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

### B03 — done
- templates/blueprint (managed block byte-identical to own rulebook), templates/records (13 record templates, `{placeholder}` markers documented in templates/README.md), 24 schemas (subset, no $ref, nullable as anyOf), plugin.json (MIT, engines >=2.1.353), marketplace.json.
- Orchestrator: author changed to "Andreas Hernitscheck" (LICENSE holder) in plugin.json and marketplace.json.
- Schema designs B04/B05 must follow: `get`/`metrics`/`export`/`rebuild-config` structures defined by B03 (rebuild-config uses camelCase keys, e.g. `oldCode`). CLI must emit `rationale` on audit-index rule objects (spec text) even though schema leaves it optional.
- `claude plugin validate . --strict` now fails only on: root CLAUDE.md warning (B20 decides), README missing (B16), icon missing (optional; B20 decides).

### B04 — done
- 213 tests green (~57 s). 13 subcommands: preflight, init-blueprint, area add, layer add, detect, trust, validate, index, status, decision new/show/renumber, rules promote.
- Extension points: `cli/registry.py` `@command(...)` (auto-discovered from `cli/commands/*.py` or `<pkg>/commands.py`; `raw=True` for hooks); `blueprint/index.py` `register_step(name, fn)`; `blueprint/validate.py` `register_check(fn)`; parsers `blueprint/audit.py`, `golden.py`, `comparisons.py` (marked EXTENSION); `status/collect.py` `_run_states`; `machine/lastrun.write_last_run`; `platform/testresults.run_tests`; `platform/trust`.
- Test convention: docstring first line starts with rule tag(s) `[area-n]`; run.py puts it into the JUnit name.
- New decisions D00059 (nextAction priority), D00060 (layer description in README block). Own blueprint: validate 0 errors, 16 warnings (rules without origin).
- Orchestrator: added `tests/reports/` and `__pycache__/` to root .gitignore.

### B05 — done
- 306 tests green (~130 s). Added: inbox status/answer/add/number/take-requests/archive, audit new/show/status, get, export, last-run.
- API for later blocks: `audit.events.create_event(bp, kind, title, *, source, areas, rules, decisions, relates, comparison, summary, reason, reason_basis, requirements, readiness, assumptions, sources, sections, today)` (architecture: sections question/result_rows/why/comparison_link/decision_link; rebuild: layer_lines/model_lines/verification_result/report_path); `audit.index.write_index/build_index`; `inbox.status.write_document/refresh`; `inbox.ops.*`; `machine.get.resolve`; `machine.export.build`.
- `last-run --skill <n> --result … (--summary|--summary-file) [--changed …] [--questions …]` (D00061, rule api-63) — skills call it at their end.
- Decisions D00061–D00063.
- Open for user (final inbox file): fixed requirement api-F4 lists the exact subcommands from the spec and lacks `last-run`.

### B06 — done
- 391 tests green (~170 s). Added inventory, history-extract, presets list/install, changelog, migrate, progress, fingerprint, api-diff, golden, lock-tests. Decisions D00064–D00068 (checks package in `api` area; `$SDD_AMBER_HOME` overrides `~/.amber`; fingerprints in `.amber/.state/fingerprints.json`; chunk IDs `<area>-<nn>`; missing migration step blocks).
- Library for B08/B09: `checks.fingerprint.store/store_protected/verify`, `checks.progress.generate/tick/verify/read_items`, `checks.apidiff.run`, `checks.golden.run`, `checks.locktests.*`; all return `CheckResult` (`.result`, `.exit_code`, `.items`, `.document()`). Restoring original rule status on tick is B08's job.
- Notes for later: `inbox/extract-plan.md` counts as an inbox item (extract/resolve skill must archive it, B12); fingerprints are local state, so a rebuild resumed from another clone cannot verify fingerprints of earlier areas (B08 decides); preset format for B14: spec.md with layer marker and `<layer>-<n>` IDs, `setup.<language>.json` with `tools`, `setup`, `amberJson`.

### B07 — done (opus)
- 428 tests green. `scripts/sdd_amber/arch/`, skills/architect (SKILL.md 69 lines, rubric.md), agents amber-architect (94), amber-judge (67). Decisions D00069–D00075.
- API for B08: `arch.flow.new_comparison/run_metrics/run_score/run_record` (dicts with exitCode/changed/next; raise `state.ArchError`), `state.next_action`, `state.pass_order`, `state.models` (uses rebuild.md models if that file exists).
- Orchestrator fix: judge prompt wrote inbox notes, which guard policy C forbids (judge may only write scores files). Judge now reports open points in its result; architect skill records them with `inbox add`.
- Open: open comparisons not shown in status.json `runs` (decide B08); inbox source names `architect`/`judge` not allowed, become `external`.

### B08 — done (opus)
- 489 tests green (~5.5 min). Packages `runs/` (shared engine), `rebuild/`, `rebuild_config/`. Decisions D00076–D00082 (fingerprints mirrored into rebuild-state.json; scaffold writes seed state without `state` key; optional steps always listed, `skipped` when unused; verdict format and `5 repair` step; restart via `rebuild resume`; per-rule regressions; JSON rebuild.md uses plain layer IDs).
- Engine API for B09: `runs.engine.make_step/new_state/start_current/pass_current/fail_current/block_current/continue_after_block/stop_blocked/insert_before_current/skip_step/pause/resume/finish/marker`; `runs.state.load/save/new_run_id/RunError`; `runs.progress.build/stalled`; `runs.live.status_document`. Template: `rebuild/flow.py`.
- Hooks API for B10: `runs.live.session_parts`, `progress_marker`, `pause_without_progress`, `run_summaries`. Guard API for B11: `runs.live.guard_info(root)` → `{kind, skeletonDone, source, oldCode}`; policy D only when `state == "running"`.
- Phase files for B13 (`skills/rebuild/phases/`): setup, variants, judge, architecture, pause, skeleton, red, green, refactor, verify, repair, review, docs, done. Skill calls `rebuild resume` once, then loops next/advance. Verifier writes `.amber/rebuild-verdicts.json` (schema `rebuild-verdicts`). rebuild-config skill: `rebuild config --check --json`, `--from`, `scaffold`.
- Known approximation: build order = data first, overview order, api/integrations last (no dependency data in overview).

### B09 — done
- 557 tests green (~8 min). `scripts/sdd_amber/implement/`, shared `runs/output.py`. Decisions D00083–D00086 (readiness detection, "question concerns scope", scope intersection, baseline regression check at start, run-owned lock entries).
- Step files for B13 (`skills/implement/steps/`): red.md, green.md, docs.md. Inputs red/green `{area, rules:[{id,text}], testPaths, assumptionsFile}`; docs `{assumptionsFile, implemented, blocked}`. Skill loop: `implement start [args]`, then next → agent → advance until not running; paused/blocked resume with `start` (no args).
- Gap (spec 3.8 inbox `source` enum lacks implement/architect): orchestrator decision → B12 adds `implement` and `architect` to the allowed sources with a decision record, instead of `external`.
- Open: implement start has no guard canary self-test (B11 decides whether to add one).

### B10 — done
- 645 tests green (~8 min). bin/sdd-amber (sh, LF, shebang), bin/sdd-amber.cmd (CRLF), hooks/hooks.json (6.7 exact), `scripts/sdd_amber/hooks/` (session_start, post_edit, stop, pre_tool stub, dispatch). `__main__` routes `hook` directly (no argparse). Decisions D00087–D00091.
- Test-only env `SDD_AMBER_PYTHON_CANDIDATES` overrides interpreter list.
- Timings on this machine (process spawn ~120 ms floor): no blueprint ~150 ms, pre-tool fast exit ~190 ms, stop ~440 ms, post-edit ~450 ms, session-start ~700 ms. Spec targets 50/300 ms not reachable here (review rules hooks-9).
- B11: replace `hooks/pre_tool.py` `run()`; routing exists.
- For user: exec bit `git update-index --chmod=+x bin/sdd-amber`.

### B11 — done (opus)
- 701 tests green (~8.5 min). `scripts/sdd_amber/hooks/guard/` (context, policies, shell, bash). Decisions D00092–D00096: `--agent` main thread (no agent_id) = main conversation; `rebuild-verdicts.json` in policy C (verifier only); Bash judged by write targets with same policies; guard reads state files directly (fast); implement start requires canary self-test (rule implement-19).
- Limits documented in `hooks/guard/__init__.py` docstring (B17 copies into docs/developer/hooks.md).
- Guard via launcher ~550 ms here (interpreter probe dominates).
- Test-run tip for later blocks: write test output to a file; piping the full run into `tail` can hang.
- B13: implement SKILL.md must attempt the canary write before every `implement start`.

### B13 — done
- skills release (39 lines), migrate (23), rebuild-config (50), rebuild (49) + 14 phase files, implement (48) + 3 step files. Self-checked frontmatter, sizes, command existence; full suite not run (B12 parallel).
- Notes: rebuild setup never passes `--trigger` (orchestrator must not decide); rebuild-config skill converts flat `--answers` into nested `rebuild config --from` JSON; implement canary before every start incl. resume.

### B14 — done
- presets/docs-split (docs-1…4, files/ index skeletons), presets/linting (linting-1…5, setup.{javascript,typescript,python,rust,go}.json; python default `uv add --dev ruff`, pip fallback in presets/README.md). 8 tests in tests/test_builtin_presets.py. No-language case already implemented in CLI.
- B17 must write docs/developer/writing-presets.md (linked from presets/README.md).

### B12 — done
- 720 tests green. Agents (56–117 lines), skills init/presets/extract/resolve/status/review (31–50 lines), review/checklist.md, tests/test_plugin_files.py (frontmatter, limits, no model names, 142 CLI mentions resolved).
- D00097 inbox sources `implement`, `architect` (data-48 removed → data-93). D00098 resolve archives extract-plan.md. D00099 resolver work files (to be superseded by B12b).
- Accepted exception: `status` skill runs only `sdd-amber status` (status-1), preflight only as fallback.
- Conflicts found → B12b.

### B15 — done
- examples/club-manager (70 files): stdlib Python src (data, members, fees, events), CLI `src/club.py`, golden adapter, 32 tagged tests + run.py, no REST (api = CLI + export file). Blueprint 66 rules in all statuses, fees-F1 + attachment + golden case, 13 decisions (D00001 superseded by D00003, shortcut D00004), audit E00001 baseline + E00002 family discount (partial), inbox needs-user (Q1, Q3 open; Q2 answered; one note).
- validate 0 errors, 1 intended warning; golden pass; tests/test_example_project.py 8 tests.
- Notes for B20: `decision new` takes the max D-number found anywhere incl. spec text references (check against 3.4); example `status` inside the parent repo flags untracked CLAUDE.md/AGENTS.md (disappears once committed). Docs: run `sdd-amber trust` before golden/tests on the example.

### B17 — done
- docs/developer: 9 documents (~1,650 lines). architecture.md keeps B01 facts (V7 row updated to 2.1.353), adds overview, package map, data flows, full deviation list D00042–D00101 plus 3 undecided differences. hooks.md matches final guard incl. B12b exceptions (D00100, D00101).
- B20: update testing.md with B18's real test file name; check cross-links developer ↔ integration ↔ user.

### B16 — done
- README.md, CHANGELOG.md ([Unreleased]), docs/user (14 files) with real CLI output from a copy of club-manager; links checked (only docs/integration/index.md pending B18).
- Orchestrator verified: `claude plugin install --scope user|project|local` exists.
- Unverified details (generic knowledge): Jest/nextest/cargo2junit JUnit setup notes in configuration.md.

### B12b — done
- Guard policy A `_state_exception`: `.amber/.state/audit-draft-source.md` and `.amber/.state/work/**` writable by main conversation and amber-resolver, denied for other plugin agents and during a running run. D00100 (hooks-46 removed → hooks-62/63/64), D00101 supersedes D00099. 4 new tests.
- Targeted modules green; full suite run hung in `test_integration_examples` (B18 work in progress) → full rerun in B20; check that module for hangs.

### B18 — done
- docs/integration (9 pages) + examples/ (8 recipes as .sh + .py, fixtures), tests/test_integration_examples.py 35 tests green (~86 s, bash+jq present).
- Example script exit codes: poll-next-action 10 = human needed; ci-gate 1 validation, 4 features not done; progress-monitor 20 paused, 21 blocked, 22 stalled, 23 aborted.
- `claude -p` flow documented from V8, tested with a fake `claude`; recipe 2's post-resolve snippet is from the spec (needs a model run; page says so).

### B19 — done
- docs/integration/agentcore: README (Verified on 2026-12-21 extended; lifecycle limits re-confirmed: idle 900 s, maxLifetime 28,800 s; 15-min request timeout still from search summary), architecture.md, agent.py (67 lines), actions.py, contract.py, workspace.py, client.py, Dockerfile (runs chmod +x on bin/sdd-amber), requirements.txt, settings.json, schemas, tests (26 green, no SDK/AWS/network). tests/run.py discovers agentcore tests by default.
- Not verified against installed packages: SDK init message shape, `context.session_id`, minimum versions; Docker image not built. Wrapper runs `sdd-amber trust` on cloned repo by default (`SDD_AMBER_TRUST=0` disables).

### Orchestrator check before B20
- Full suite (before agentcore discovery was added): 767 tests, 0 failed, 646 s.

### B20 — done
- Full suite 793 tests, 0 failed (643 s, incl. agentcore + integration examples). After later small edits (help text, skill last-run lines) only test_plugin_files + test_own_blueprint re-run (green).
- `claude plugin validate . --strict`: one warning left (root CLAUDE.md not loaded as plugin context) → kept for dogfooding, decision recorded; icon added (`.claude-plugin/icon.png`, placeholder).
- Own blueprint: audit events E00001–E00032; 434 rules implemented, 223 planned (192 without tagged test — mostly prompt/skill behavior and layers; 31 review rules not hand-reviewed), 2 removed; validate 0 errors 0 warnings.
- Example: validate 0 errors, 1 intended warning. Headless smoke `/sdd-amber:init` in scratch project: ok in 34 s.
- Decisions D00102–D00104. Open questions: `.amber/inbox/open-questions-2026-12-21.md` (9 questions).
- Orchestrator: deleted scratch folder `.state-build/`. No git writes during the build.

## Build finished

## Repair round (after the first real run in x_hello_go)
Problems found: the guard called the project's own files "outside the project" (project reached through a Windows link); the readiness check treated the word "failed" inside a sentence as a failed point, so implement had an empty scope; init, implement and resolve asked too much; the canary self-test showed a hook error.
Fixes (decisions D00105–D00110, rules hooks-65, implement-20/21, init-24/25, presets-26, resolve-49; audit event E00033):
- `platform/paths.py`: second comparison after resolving links and junctions.
- `implement/scope.py`: readiness fails only on a marker at the start of a line or value, or an unticked box.
- `init/testsetup.py` (new): picks and trusts the test command from project files or `layers/tech`; used by `init-blueprint` and `implement start`. The implement canary self-test is removed (the rebuild keeps its own).
- `skills/init`: no argument, no question. `skills/implement`: no self-test step. `agents/amber-resolver.md`: decide instead of ask. `presets install`: no no-language question; installing again completes the tools once a language is known.
Model for this round: sonnet, no subagents.

### Repair round 2 (no dialog, faster tests)
- D00111: `resolve`, `extract` and `release` never ask in the conversation; the inbox is the dialog. Rules resolve-50, extract-28/29, release-15/16 (audit event E00034). `extract` reads history only with `--history`; `release` bumps project files only with `--bump-files`.
- `tests/run.py` runs tests in parallel worker processes (`--jobs N`, default CPU count up to 8; `--jobs 1` is serial). Full suite: about 12 min before, about 5 min now.

### Repair round 3 (quieter runs)
- D00112/hooks-66: stop check lists planned rules only after code edits (not after `resolve`).
- D00113/implement-22: assumption notes of a run become `Origin: ai` decision records and are archived (no follow-up questions). Resolver prompt now settles layout, line endings, error form and platform differences in the rules.
- D00114/implement-23, release-17: a finished implement run starts `release` itself; `release` is model-invocable.
- D00115/api-64, api-65: failed commands are logged to `.amber/.state/errors.jsonl`; `inbox status --exit-zero` (skills use it) avoids the false "1 failed".
- Resolve starts one resolver for all groups when there are few files (fewer cold starts).

### Repair round 4 (progress for every phase, implement review loop)
- D00117/status-29, status-30: `progress.json` for every skill (`run.kind` = skill, phase `skill`, step `label`); `preflight` begins, `sdd-amber phase step <id>` moves, `last-run` ends; an open run owns the file; nested skills keep the outer progress. Module `runs/skill_progress.py`.
- D00116/implement-24, implement-25, hooks-67: after `5 docs`, `6 review <n>` (fresh `amber-reviewer`, JSON findings in `.amber/.state/review/<run>/`) and `7 fix <n>` while new high/medium findings come back and rounds are left (`implement.reviewRounds`, default 2). Each finding is fixed at most once; open ones become one `shortcut` decision. `counts.review` in progress.json and status. Module `implement/review.py`.

### Repair round 5 (x_hello_go review: lint setup, review rules, stop hook, write lock)
- D00120/hooks-68 (replaces hooks-31): the stop check does not pause a run whose handed-out step is still worked on (not stalled).
- D00118/implement-26, implement-27, presets-27 (replaces presets-22), presets-28: `implement start` completes language presets whose tools were never chosen; setup that did not run waits as `setupPending`, `lintOnEdit` as `deferred`; a `tools` step runs the setup and the lint check. The review loop checks planned `Verify: review` rules and promotes those without open findings.
- D00119/data-94: `platform/locking.py`, one OS write lock per blueprint; atomic replace retries on Windows.
- api-66 (`last-run` plain paths/IDs), status-31 (inbox/status.json refreshed after inbox changes, `[a, b]` area lists); fold_assumptions demotes note headings; skill progress marks `finish` done; resolver agent documents the requirement `type` values.
