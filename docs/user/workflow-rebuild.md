# Workflow: rebuild

A rebuild writes the software again from the blueprint and the behavior tests, usually with a stronger model. The old code is not the source of truth.

```
 SESSION 1: old project                   SESSION 2: target directory
 ─────────────────────────                ─────────────────────────────────
 /sdd-amber:resolve                       claude   (new session, in the target)
   (inbox empty)                          /sdd-amber:rebuild
 /sdd-amber:rebuild-config                  ... runs for a long time ...
   writes .amber/rebuild.md               report in .amber/inbox/
   creates the target directory           /sdd-amber:resolve
```

## Before you start

- `validate` passes and the inbox is empty. `rebuild-config` stops otherwise (you can override that, and the open items then appear in the report).
- Rules without a test cannot be verified by a script in a rebuild. `status` lists them. Add tests or golden cases first for behavior you care about.
- Rules marked `Verify: review` are judged by a verifier agent. Their result can be `unverified`.

## Session 1: rebuild-config in the old project

```
/sdd-amber:resolve
/sdd-amber:rebuild-config
```

`rebuild-config` runs a precondition check and asks eight things:

| # | Question | Recommended |
|---|---|---|
| 1 | Per layer: keep or free (`behavior` is always kept) | `tech` free, the others keep |
| 2 | Shortcuts in kept layers: keep as they are, or stop and write the wish into the inbox | keep |
| 3 | A model per phase: `architect`, `judge`, `tests`, `implement`, `verify`, `review` | the strongest model for `architect` and `review` only |
| 4 | Old code: `reference-only` (only the architect may read it) or not at all | reference-only |
| 5 | Target directory (a new one, next to the project) | `../<project>-rebuild` |
| 6 | Build order of areas | the proposal: data first, `api` and `integrations` late |
| 7 | Pause after the architecture for your review | yes, for the first rebuild |
| 8 | Run a review at the end | yes |

After you confirm, it writes `.amber/rebuild.md` and creates the target: a copy of the blueprint without inbox contents and `.state/`, with `audit/` and `CHANGELOG.md`. Every `implemented` and `shortcut` rule is set to `planned` there, because the code does not exist yet. The original status is remembered and restored when a rule's test passes. No code, tests or docs are copied. Old code is never a template.

At the end it prints how to start. These four steps are the same on every run:

1. The plugin must be enabled for the target directory (automatic with a user-scope install).
2. Open a new Claude Code session in the target directory. Use `claude --add-dir <old project>` if old code is reference-only.
3. Use a permission mode that accepts file edits (see below).
4. Run `/sdd-amber:rebuild`.

Why a second session? All writes stay in the session's project. The new project has its own blueprint from the first minute, and the hooks guard exactly the directory being built.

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

The commands in `amber.json` that the architect configures are trusted automatically at the end of the architecture step. They are printed in the pause summary.

## Session 2: run rebuild in the target

```
cd ../club-manager-rebuild
claude --add-dir ../club-manager --permission-mode acceptEdits
/sdd-amber:rebuild
```

The skill runs a loop. The state is in `.amber/rebuild-state.json`, not in the conversation, so compaction does no harm.

```
 0 setup           progress list, guard self-test (canary write must be denied)
 1 variants/judge  architecture comparison, when layers/tech is free
 1 architecture    the architect writes layers/tech: rules and decisions
   [pause]         optional: you read the summary
 1 skeleton        build files, test runner with JUnit report, no domain logic
 per area:
 2 tests red       tests written; gate: none of them passes yet
 3 code green      code written; gate: tests pass, no test file changed
 4 refactor        all green, lint
 5 verify          hard checks + verifier agent -> report
 6 review          optional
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

If you chose a pause, the run stops after the architecture step with status `paused`. The orchestrator prints a summary of about 15 lines: the chosen technology, the module mapping per area, the configured commands, the test report path, protected paths, and the migration plan for existing data. Read the decisions in `.amber/layers/tech/`. Change them if you want (supersede a decision with a new one). Then start `/sdd-amber:rebuild` again.

You can also pause any time with `sdd-amber rebuild pause`, to edit by hand. Resume with `/sdd-amber:rebuild` (or `sdd-amber rebuild resume`).

If the model stops for several turns without progress, the Stop hook lets the session end and sets the run to `paused` with the reason "stopped without progress".

## Resume

Closed the session, lost the connection, crashed? Open a new session in the target directory and run `/sdd-amber:rebuild`. The state file says where to continue. The session start line says `rebuild in progress` or `paused`. You can commit `.amber/` including the state files, so another clone can continue.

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
- open items of the old project if you used the inbox override.

**Unverified** items are things no script could check: a golden case without an adapter, a YAML file that cannot be read, or a review rule where the verifier gave the verdict `unverified`. Each has a one-line reason. Check these yourself. The rebuild finishes with `passed-with-unverified`, and the first line of the report says so. Never read it as `passed`.

The rebuild is not finished while any check fails, no matter what the model says.

## After the rebuild

The CLI writes a `rebuild` audit event and removes the test lock. Run:

```
/sdd-amber:resolve
```

in the target. It handles the assumptions file (`inbox/rebuild-assumptions-<date>.md`, written even if empty), the review findings and open items. Later, `sdd-amber rebuild clean` archives the run's state files.

The target project is a normal sdd-amber project with its own blueprint. You can maintain it, or rebuild it again.

## See also

- [architecture-comparison.md](architecture-comparison.md): phase 1.
- [troubleshooting.md](troubleshooting.md#the-rebuild-is-blocked)
