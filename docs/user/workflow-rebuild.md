# Workflow: rebuild

A rebuild writes the software again from the blueprint and the behavior tests: with a stronger model, in another programming language, with another framework or with a new design. The old code is not the source of truth.

A rebuild always happens in a **new project**. You carry one folder from the old project to the new one and never copy anything else.

```
 OLD PROJECT                              NEW PROJECT (empty folder, own Claude Code session)
 ─────────────────────────                ─────────────────────────────────────────────
 1 /sdd-amber:rebuild-export              2 /sdd-amber:init
     writes .amber/rebuild/export/  ──►   3 copy the content into .amber/rebuild/import/
                                          4 /sdd-amber:rebuild-import     (one question)
                                          5 optional: more material, new wishes
                                          6 /sdd-amber:rebuild            (runs for a long time)
                                          7 /sdd-amber:resolve            (assumptions, findings)
```

A complete example with every command and its output: [example-rebuild-go-to-nodejs.md](example-rebuild-go-to-nodejs.md).

## Step 1: export, in the old project

```
/sdd-amber:rebuild-export
```

It asks nothing and collects everything in `.amber/rebuild/export/`:

| Content | What it is |
|---|---|
| `blueprint/` | all areas and layers with rules, decisions, attachments, examples and the audit trail |
| `inbox/` | your open inbox items, if there are any |
| `CHANGELOG.md` | the changelog, if there is one |
| `manifest.json` | what was detected: language, framework, layers with content, build order |
| `START-HERE.md` | the next steps, for you |

Good to know:

- **Damaged files are repaired.** A stray character in a header line, for example, is fixed by the skill and named in its summary. Only when a repair would need a decision about content does it ask you.
- **Nothing else stops you.** Open inbox items travel with the export. Rules without a test and rules marked `Verify: review` are only mentioned: a script cannot check them in the rebuild, so add tests first for behavior you care about.
- Your old project is not changed otherwise. Run the export again whenever you like; it replaces the earlier one. The folder is not committed to git.

## Step 2 and 3: a new project, and the copy

Create an empty folder, open Claude Code there and run `/sdd-amber:init`. It creates `.amber/rebuild/import/`. Copy the **content** of the export folder into it, with your file manager or in a terminal:

```
cp -r ../calculator/.amber/rebuild/export/. .amber/rebuild/import/
```

```powershell
Copy-Item ..\calculator\.amber\rebuild\export\* .amber\rebuild\import\ -Recurse
```

Copying the whole `export` folder into `import` works too. The old project is not needed after this step; the new one may be on another computer.

## Step 4: import, in the new project

```
/sdd-amber:rebuild-import
```

It shows what it found and asks one question:

- **Everything as it was**: same technology, same design, same everything.
- **Choose what changes**: you get a numbered list and answer in one line, for example `1 Node.js, 2 Fastify, 4`. A number with a wish sets the direction; a number alone leaves the choice to the architect.

| Aspect in the list | Changing it means |
|---|---|
| Programming language, Framework, Other technology | the technology layer is decided again; your wishes are binding |
| Design | the design rules are decided again |
| Texts and tone, Operations, Documentation, Linting | the same for that layer (listed only when it has content) |

Behavior is not in the list. It is always taken over; that is the point of a rebuild. New or changed behavior goes through the inbox (step 5).

Then it prepares everything without another question:

- The blueprint is taken over. Every built rule becomes `planned`, because the code does not exist yet; its former status returns when its tests pass.
- Your choice is written to `.amber/rebuild/import/choices.md`, the settings to `.amber/rebuild.md`.
- Your own reference blocks in `CLAUDE.md` and existing inbox files stay. Imported files never overwrite an inbox file.

**The new project already has rules of its own?** The import says so and asks whether to replace them. A backup is made first (`.amber/.state/backup-…`). Nothing is replaced without your answer.

**Defaults you were not asked about**, all in `.amber/rebuild.md`, editable until the start:

| Setting | Default |
|---|---|
| Models per phase | those of the old project's `amber.json` |
| Old code | not used. `old-code: reference-only` lets only the architect read it (start with `claude --add-dir <old project>`) |
| Pause after the architecture | no. `pause-after-architect: yes` stops the run once, so that you can review the design before code is written |
| Review at the end | yes |
| Build order | data first, then the areas, `api` and `integrations` last |
| Shortcuts | kept as they are |

## Step 5: add what you want (optional)

- **More material** into `.amber/rebuild/import/`: notes, screenshots, an interface description, a style guide. The architect, the test writers and the implementers get the list of these files. They add detail; the rules win when both disagree.
- **New or changed behavior** into `.amber/inbox/requests.md`, then `/sdd-amber:resolve`. The new rules are planned and get built together with the rest.
- **Open items of the old project** lie in the inbox. Run `/sdd-amber:resolve` if they should be part of the rebuild. Left alone, they are listed in the final report.

## Permissions for a long run

A rebuild runs for a long time and writes many files. If every action needs your click, you will sit next to it. Decide before you start:

| Setting | Why |
|---|---|
| Permission mode that accepts edits (`acceptEdits`, or `--permission-mode acceptEdits`) | file writes are not asked one by one |
| `Bash(sdd-amber *)` | the loop runs only this command |
| The test command, for example `Bash(python tests/run.py)` | red and green steps run tests (the CLI runs `testCommand` itself; agents also run it) |
| Package manager commands the skeleton needs, for example `Bash(npm install *)`, `Bash(uv add *)`, `Bash(uv run *)` | dependencies and linters |
| Linter and formatter commands, for example `Bash(npx eslint *)` | the refactor step |

Do not allow git write commands (`git commit`, `git push`, `git add`...). The plugin never uses them, and the guard denies them during a run. Rules that you do not pre-allow will cause a prompt at the moment they are first needed. Answer once ("don't ask again") and the run continues. Prompts of Claude Code are outside the plugin's control.

The commands in `amber.json` that the architect configures are trusted automatically at the end of the architecture step. They are in `.amber/amber.json`.

Areas without any rule (often `data` or `integrations`) are skipped in the test and code steps.

## Step 6: run the rebuild

In the new project:

```
claude --permission-mode acceptEdits
/sdd-amber:rebuild
```

The skill runs a loop. The state is in `.amber/rebuild-state.json`, not in the conversation, so compaction does no harm.

```
 0 setup           progress list, guard self-test (canary write must be denied)
 1 variants/judge  architecture comparison, when layers/tech is free
 1 architecture    the architect writes layers/tech: rules and decisions
   [pause]         only with pause-after-architect: yes
 1 skeleton        build files, test runner with JUnit report, no domain logic
 per area:
 2 tests red       tests written; gate: none of them passes yet
 3 code green      code written; gate: tests pass, no test file changed
 4 refactor        all green, lint
 5 verify          hard checks + verifier agent -> report
 6 review          another model reviews; findings are fixed, then reviewed again
 7 docs            docs and README, assumptions file
 done
```

You see short lines per step. The conversation does no rebuild work itself. Only the CLI moves the state.

What the gates guarantee:

- **Red proof:** a tagged test that passes before any code exists is invalid and must be fixed.
- **Green:** all tagged tests of the area pass, no earlier test fails, locked test files are unchanged (hash check), protected test configuration is unchanged.
- **Ticking:** a rule is ticked in `rebuild-progress.md` only by the CLI, when all tests tagged with its ID pass. A model cannot tick it.
- **Guard hook:** the implementer cannot write test files, locked files or protected paths. Old code is readable only by the architect (reference-only).

## Pause

By default the rebuild runs through until the software is finished.

With `pause-after-architect: yes` the run stops once after the architecture step with status `paused`. **At this point there is no software yet, only the design.** Start `/sdd-amber:rebuild` again to build it. The orchestrator prints a summary of about 15 lines: the chosen technology, the module mapping per area, the configured commands, the test report path, protected paths, and the migration plan for existing data. Read the decisions in `.amber/layers/tech/`. Change them if you want (supersede a decision with a new one). Then start `/sdd-amber:rebuild` again.

You can also pause any time with `sdd-amber rebuild pause`, to edit by hand. Resume with `/sdd-amber:rebuild` (or `sdd-amber rebuild resume`).

If the model stops for several turns without progress, the Stop hook lets the session end and sets the run to `paused` with the reason "stopped without progress".

## Resume

Closed the session, lost the connection, crashed? Open a new session in the new project and run `/sdd-amber:rebuild`. The state file says where to continue. The session start line says `rebuild in progress` or `paused`. You can commit `.amber/` including the state files, so another clone can continue.

## Blocked

After `rebuild.maxAttempts` failed attempts (default 3) of a step, it is blocked.

- A blocked **code green** step does not stop the run. The area's remaining rules stay unticked, and the run continues with the next area.
- Any other blocked step stops the run with status `blocked`. The summary names the reason and the inbox item.

Typical causes and what to do:

| Cause | What to do |
|---|---|
| A test seems wrong (`inbox/rebuild-test-doubt-<area>.md`) | Decide if the rule or the test is wrong. Fix the rule via the inbox and `resolve`, or tell Claude to fix the test while the run is paused. |
| Guard self-test failed | Hooks are not active in this session: enable the plugin for this directory, or remove disabled hooks. |
| Gate keeps failing | Read the gate output (`sdd-amber rebuild status`), fix the cause, start `/sdd-amber:rebuild` again. The attempt counter is reset. |

## Reading the report

When the verification step runs, the CLI writes `inbox/rebuild-report-<date>.md`. Its first line is the result:

| Result | Meaning |
|---|---|
| `passed` | Every item is checked and passes. |
| `passed-with-unverified` | Nothing failed, but some items could not be checked mechanically. You must sign them off. |
| `failed` | At least one item fails. A repair attempt follows; after the attempt limit, the run is blocked. |

The report lists:

- every rule with `Verify: test` and whether its tests pass;
- the test fingerprint check (any change to a locked test file is an alarm);
- the protected test configuration;
- the API contract diff (`api-diff`) and the golden files;
- fixed requirements: each needs a passing test or a `pass` verdict;
- review items with the verifier's verdict;
- open test doubts and blocked areas;
- open inbox items that came with the export and were not resolved.

**Unverified** items are things no script could check: a golden case without an adapter, a YAML file that cannot be read, or a review rule where the verifier gave the verdict `unverified`. Each has a one-line reason. Check these yourself. The rebuild finishes with `passed-with-unverified`, and the first line of the report says so. Never read it as `passed`.

The rebuild is not finished while any check fails, no matter what the model says.

## The review loop

After all checks have passed, a fresh agent (`review` model) that did not write the code reviews the project.

```
6 review -> 6 fix 1 -> 6 review 2 -> 7 docs
```

- Findings of severity high or medium go to a fix. Afterwards tests, lint and all checks run again.
- **One finding is fixed at most once.** If it comes back, it is not tried again.
- The number of rounds is `implement.reviewRounds` in `.amber/amber.json` (default 2, the same setting as for `implement`). New findings of the last round are not fixed any more.
- What stays open is written down as one decision with status `shortcut`. Nothing blocks the rebuild. To have it solved, write a wish into `.amber/inbox/requests.md`.
- `review-at-end: no` in `.amber/rebuild.md` switches the loop off.

## After the rebuild

The CLI writes a `rebuild` audit event, removes the test lock and copies the changelog of the old project into the project root (unless you already have one). These files are left in `.amber/inbox/`, on purpose:

| File | What it is |
|---|---|
| `rebuild-report-<date>.md` | the result of all checks |
| `rebuild-assumptions-<date>.md` | assumptions and open points of the agents, collected in one file |
| `requests.md` | always there: the place for your wishes |

While the rebuild runs you may also see `architect-<date>-<n>.md`: single open points. They need no action. At the end they are collected in the assumptions file.

Then the version and the changelog section are written automatically, as after `implement` (`/sdd-amber:release` runs by itself). Run:

```
/sdd-amber:resolve
```

in the new project. It handles the assumptions file (`inbox/rebuild-assumptions-<date>.md`, written even if empty) and open items. Later, `sdd-amber rebuild clean` archives the run's state files.

The new project is a normal sdd-amber project with its own blueprint. You can maintain it, or rebuild it again.

## See also

- [example-rebuild-go-to-nodejs.md](example-rebuild-go-to-nodejs.md): the whole way, step by step.

- [architecture-comparison.md](architecture-comparison.md): phase 1.
- [troubleshooting.md](troubleshooting.md#the-rebuild-is-blocked)
