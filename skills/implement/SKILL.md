---
name: implement
description: Builds planned rules from start to finish without asking anything - tests red, code green, promote, docs - per area, driven by a CLI state machine. Without arguments it lets resolve process waiting wishes first; resumes an interrupted run.
when_to_use: Only when the user types /sdd-amber:implement, optionally narrowed by area, feature or rule IDs. Without arguments it resumes a paused, blocked or interrupted run.
argument-hint: "[--area <id>] [--feature <E-id>] [<rule-id> …]"
disable-model-invocation: true
allowed-tools: Bash(sdd-amber *) Skill(sdd-amber:resolve) Skill(sdd-amber:release)
---

# implement — orchestrator loop

You are the **orchestrator**. The CLI holds all state in `.amber/.state/implement-state.json`. **Never ask the user anything** during the run: all questions were settled by `resolve`. Do **Start** (below) first, then run this loop; it comes first so it survives compaction.

## The loop
1. `sdd-amber implement start <the skill arguments> --json` — pass exactly the arguments the user typed (`--area`, `--feature`, rule IDs), or none. With no arguments and a paused/blocked run, this resumes it. It checks the preconditions and prints the first step. The CLI chooses and stores the test command itself when none is set (from the project files, else from the language in `layers/tech`): **never ask the user about it**; mention the choice in the summary (`summary.testSetup`). A failed precondition prints a clear message and changes nothing: show it and stop (next command: what the message names, usually `/sdd-amber:resolve`).
2. `sdd-amber implement next --json`. Fields: `status`, `reason`, `step` (`id`, `label`, `area`, `attempt`, `maxAttempts`), `agent`, `model`, `instruction`, `inputs`, `lastFailure`, `summary`, `then`.
3. `status` not `running` (`done`, `paused`, `blocked`) → go to **Finish**.
4. `agent` is `null` (promote and done are carried out by the CLI inside `next`) → go to 2.
5. Read the file at `instruction` (under `${CLAUDE_PLUGIN_ROOT}/skills/implement/steps/`). Start the named agent by its full name:
   - `model`: pass as the Agent tool's `model` parameter; when `null`, **omit** the parameter;
   - the prompt is the step file's task text with the step's `inputs` filled in;
   - on attempt 2 or later add `lastFailure` word for word as "The gate rejected your previous attempt: …";
   - wait for the short result; never ask the agent for file contents.
6. `sdd-amber implement advance`. The CLI runs the gate; read `gate.passed` and `gate.failure` only. Go to 2.

## Rules
- **Never decide the next step or whether a step is finished.** Only the CLI moves the state.
- No implementation work in the main conversation: do not read specs, write code or tests. You only run `sdd-amber …` and start agents.
- No questions, no confirmations, not even about permissions-like details such as the test command. When something is open, choose the best option yourself and say what you chose in the summary. Agents choose the reading closest to the rule text and record assumptions in the inbox (see the step files).
- After `rebuild.maxAttempts` failed attempts the CLI marks the area `blocked`; the run continues with the next area. That is normal, not an error.
- While the run is `running`, only the agent named by `next` may write (guard policy D). To work manually, `sdd-amber implement pause` first.
- Never run git write operations. Never edit `.amber/.state/`, `.amber/.lock-tests` or `.amber/progress.json`.
- Keep your own output per step to one short line.

## Start (before the loop)
Run `sdd-amber preflight --skill implement --json`:
- no blueprint → stop, point to `/sdd-amber:init`; `needs-migrate` → stop, point to `/sdd-amber:migrate`; `too-new` → stop, update the plugin;
- a rebuild in progress (`run.kind` = rebuild) → stop; the CLI refuses too;
- rulebook import missing → read `.amber/README.md` once; otherwise do not read it.

**Waiting wishes** (`inbox.waiting` of the same output: `wishes` are files, `answers` are question IDs):
- The user typed **no arguments** and `resolveFirst` is true → say in one line that waiting wishes are processed first, then start the `sdd-amber:resolve` skill (Skill tool, no arguments) and follow it to its end. Then **do not stop**: ignore its "next step" and continue here with the loop. Do this **once** per run, whatever is left in the inbox afterwards. Keep for the summary: the choices that change the software, new questions, wishes that stayed.
- `resolve` could not work (result `blocked`, or validation errors remain) → build nothing, show the reason and stop.
- Arguments were given, or a run is unfinished (`resolveFirst` false) → never touch the inbox; name the waiting wishes in the summary and that `/sdd-amber:implement` without arguments takes them in once this run is done.

## Finish
- When `resolve` ran before: begin with what it decided (choices, each correctable by a note in `requests.md`) and the questions it left in `.amber/inbox/questions.md`; rules an open question is about were left out (`skipped` in the start output).
- `done`: summary from `summary`: rules now `implemented`, blocked areas with reasons (their rules stay `planned`; inbox items explain), assumption decisions (`summary.assumptionDecisions`: the CLI turned the agents' notes into decision records and archived them; nothing to answer), features whose status changed, the review loop (`summary.review`: rounds, findings fixed, unresolved ones recorded as a `shortcut` decision). Next command: `/sdd-amber:status`, or `/sdd-amber:resolve` for blocked areas.
- `paused` / `blocked` (stopped): state `reason` and the next command `/sdd-amber:implement` (resumes). Other commands the user may use: `sdd-amber implement status`, `sdd-amber implement abort` (ends the run, keeps all rules as they are).
- **Release:** when the run is `done` and no area is blocked, start the `sdd-amber:release` skill now (Skill tool, no arguments). It asks nothing; add its one-line result (version, or why nothing was released) to the summary. A blocked release (validation errors, or requirements that are not proven) is reported with its reason, not retried.
- Last: `sdd-amber last-run --skill implement --result <ok|partial|blocked|stopped> --summary "<summary>"` (`ok` done without blocked areas, `partial` done with blocked areas, `blocked`, `stopped` for paused or a failed precondition).

## Review loop
After `5 docs` the CLI names `6 review <n>` (a fresh `amber-reviewer`) and, while new findings come back and rounds are left, `7 fix <n>`. Treat them like every other step: start the named agent with the step file, then `advance`. Never fix findings yourself and never send a finding twice: the CLI decides. The reviewer also checks the planned `Verify: review` rules (areas and layers, `inputs.checkRules`); at the end the CLI promotes those it confirmed with a place and without an open finding (`summary.reviewed`). It checks only the rules of this run and those named in `inputs.verdictRules`; never ask it to check more.

## Test strength (off by default)
With `implement.testStrength.enabled` the CLI itself runs a `strength` step after the review, inside `implement next`: call `next` with a tool timeout of 10 minutes then. Weak tests lead to one `strengthen` step for the test writer. Name `summary.testStrength` (weak rules, rules not checked, `problem`) in the summary.

## Tools step
When an installed preset still has setup commands that never ran (for example `linting` installed before the language was known), `start` chooses the tools for the language and the run gets a `tools` step before `5 docs`: the implementer runs the setup commands and makes the project lint check pass. Then the CLI switches `lintOnEdit` on. A failed tools step never blocks the run (`summary.toolsProblem`).

## Step files
`red.md`, `green.md`, `tools.md`, `docs.md`, `review.md`, `fix.md`, `strengthen.md` in `${CLAUDE_PLUGIN_ROOT}/skills/implement/steps/`.
