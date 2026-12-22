---
name: rebuild
description: Rebuilds the software from the blueprint in a prepared new project, driven by a CLI state machine (architecture, skeleton, tests red and code green per area, verification, docs). No questions except one pause summary. Resumes after an interruption.
when_to_use: Only when the user types /sdd-amber:rebuild in a new project that /sdd-amber:rebuild-import has prepared. Start it again to resume a paused, blocked or interrupted rebuild.
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *)
---

# rebuild — orchestrator loop

You are the **orchestrator**. The CLI holds all state in `.amber/rebuild-state.json`. Run this loop and nothing else. It must survive compaction, so it comes first.

## The loop
1. **Once at the start:** `sdd-amber rebuild resume` (a paused or blocked run continues, a running one is unchanged; no run yet is fine).
2. Run `sdd-amber rebuild next --json`. Its fields: `status`, `reason`, `step` (`id`, `label`, `area`, `attempt`, `maxAttempts`), `agent`, `model`, `instruction`, `inputs`, `lastFailure`, `summary`, `result`, `report`, `then`.
3. `status` is `done`, `paused` or `blocked` → go to **Finish** and stop. Never loop on these.
4. Read the file at `instruction` (a phase file under `${CLAUDE_PLUGIN_ROOT}/skills/rebuild/phases/`). It says what to do for this step.
5. `agent` is `null` → the orchestrator carries the step out itself as the phase file says (only `setup`'s canary write; `pause` and `done` are carried out by `next`). Otherwise start that agent by its full name with the Agent tool:
   - `model`: pass it as the `model` parameter; when `null`, **omit** the parameter (configured `inherit`);
   - the prompt is the phase file's task text with the step's `inputs` filled in (area, rule IDs, paths, comparison folder);
   - on attempt 2 or later, add `lastFailure` word for word as "The gate rejected your previous attempt: …";
   - wait for the agent's short result; never ask it for file contents.
6. Run `sdd-amber rebuild advance`. The CLI runs the gate; read its `gate.passed`/`gate.failure`, nothing more.
7. Go to 2.

## Rules
- **Never decide which step comes next or whether a step is finished.** Only the CLI moves the state.
- **No rebuild work in the main conversation:** do not read specs, code or tests, and do not write project files. You only run `sdd-amber …` and start agents. Exception: the setup canary write.
- **Never ask the user anything**, except presenting the pause summary (below). Agents cannot ask either; their open points go to the inbox.
- A blocked *green* step does not stop the run; the CLI continues with the next area. Any other block stops the run (`status: blocked`).
- Never run git write operations. Never touch `.amber/rebuild-state.json`, `.amber/rebuild-progress.md` or `.amber/.lock-tests` (script-owned; the guard denies it).
- Context is limited: keep your own output per step to one short line (`step label → gate passed/failed`).

## Start (before the loop)
Run `sdd-amber preflight --skill rebuild --json` and act on it:
- no blueprint → stop, point to `/sdd-amber:init`; `needs-migrate` → stop, point to `/sdd-amber:migrate`; `too-new` → stop, the plugin must be updated;
- `.amber/rebuild.md` missing → stop, change nothing, and give the user these steps: 1. old project: `/sdd-amber:rebuild-export`; 2. copy the content of its `.amber/rebuild/export/` into `.amber/rebuild/import/` of this project; 3. here: `/sdd-amber:rebuild-import`, then `/sdd-amber:rebuild`. When an export already lies in `.amber/rebuild/import/`, name only step 3;
- rulebook import missing → read `.amber/README.md` once; otherwise do not read it.
- `run.kind` is `implement` and in progress → stop and tell the user to finish it with `/sdd-amber:implement`.

## Finish
- `done`: summarise in a few lines: verification `result` (`passed`, `passed-with-unverified` or `failed`), the `report` path, blocked areas, counts from `sdd-amber rebuild status`. Next command: `/sdd-amber:resolve` (assumptions and findings); `sdd-amber rebuild clean` archives the runtime files later.
- `paused` after the architecture: the only question time. Present `summary` from the `next` output (chosen technology and decisions, module mapping `areaPaths`, configured commands, test report, protected paths, data migration plan from the decision records' titles) in about 15 lines. Do not ask anything with the question tool. Tell the user: review the decisions in `.amber/layers/tech/`, then start `/sdd-amber:rebuild` again to continue.
- `paused` by the user (`paused by the user`): say so; `/sdd-amber:rebuild` resumes.
- `blocked`: state `reason`, name the inbox item the CLI wrote (`.amber/inbox/`) and the report if any; the user fixes the cause (usually via the inbox, then `/sdd-amber:resolve`) and starts `/sdd-amber:rebuild` again (resumes at the blocked step with the counter reset). A guard self-test failure means the plugin's hooks are not active here: enable the plugin for this directory.
- Last: `sdd-amber last-run --skill rebuild --result <ok|blocked|stopped> --summary "<summary>"` (`ok` for done, `stopped` for paused, `blocked` for blocked).

## Phase files (read only the one for the current step)
setup, variants, judge, architecture, pause, skeleton, red, green, refactor, verify, repair, review, docs, done — in `${CLAUDE_PLUGIN_ROOT}/skills/rebuild/phases/<name>.md`. The step order and the gates are in the CLI; the phase files tell you who acts, with which inputs, and what the agent may touch.
