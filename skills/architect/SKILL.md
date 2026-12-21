---
name: architect
description: Compares up to three architecture variants for a hard-to-undo change - designed by a strong model, measured by script, scored by a judge in two swapped passes - and records the winner as a decision. Never asks the user.
when_to_use: Start it on your own when a change meets an architecture trigger T1-T5 of the rulebook (supersedes a tech decision, new framework/storage/broker/service/runtime, 3+ areas, incompatible data or contract change, new module or changed communication). Also when the user asks for an architecture comparison, or to continue an interrupted one.
argument-hint: [topic]
disable-model-invocation: false
allowed-tools: Bash(sdd-amber *)
---

# architect — compare architecture variants

## The most important rules (keep them even after compaction)
- **Never ask the user anything.** Not about variants, not about the winner. Open points go to the inbox (`sdd-amber inbox add`), including the `Open points:` line of every judge result (the judge cannot write the inbox itself).
- **The CLI holds the state** in `.amber/layers/tech/comparisons/A<nnnnn>/state.json`. Every `sdd-amber arch …` command prints `next` (with `--json`): do exactly that next action. Never decide steps from memory.
- **You never score, compute or pick the winner yourself.** Agents design and judge; `sdd-amber arch metrics|score|record` measure and decide.
- Start agents by full name: `sdd-amber:amber-architect` (design) and `sdd-amber:amber-judge` (judging). Pass the model the CLI prints (`next.model`) as the Agent tool's `model` parameter; when it is `null` (configured `inherit`), omit the parameter.
- Agents return only a short result block. Never ask an agent for file contents; never read the variant or score files into the conversation unless a step fails and you must name a problem.
- Never run git write operations. Never change files outside `.amber/`.

## Step 0 — preflight
Run `sdd-amber preflight --skill architect --json` and act on it:
- no blueprint → stop and point to `/sdd-amber:init`; `needs-migrate` → stop and point to `/sdd-amber:migrate`; `too-new` → stop: the plugin must be updated;
- rulebook import missing → read `.amber/README.md` first.

## Step 1 — find or start the comparison
1. Run `sdd-amber arch status --json`. If `open` lists a comparison, continue it (go to the loop with its ID). With a topic argument, continue only the comparison with the same topic; `arch new` with the same topic also resumes it.
2. Otherwise start one:
   `sdd-amber arch new --topic "<topic>" --areas <ids> [--rules <ids>] [--trigger T1..T5] [--started-by user --preference "<what the user said they prefer>"] [--supersedes <D-ids>] --json`
   - `--topic`: the skill argument, or a short name of the change that met the trigger.
   - `--areas`: the affected areas from `behavior/overview.md`; `--rules`: the rule IDs already known to be in scope.
   - `--trigger`: the trigger that applies (Claude-started); omit it when the user asked for the comparison and use `--started-by user`; add `--preference` only when the user named a preferred solution.
   - `--supersedes`: the `layers/tech` decisions the change may replace (trigger T1).
   - `recent-comparison` error: a comparison of the same topic younger than 30 days still applies. Follow its decision and stop (summary says so). No comparison runs either when the user prescribed the solution literally: then record a decision with `sdd-amber decision new --area tech --origin user …` and `sdd-amber audit new --kind architecture …` instead of this skill.

## Step 2 — the loop (repeat until `next.action` is `done` or `blocked`)
Run `sdd-amber arch status <id> --json` whenever you are unsure, and do what `next` says:

**`design`** — start one `sdd-amber:amber-architect` agent (model `next.model`) with this task:
> Mode: comparison. Comparison folder: `<next.folder>`. Topic: <topic>. Areas: <areas>. Rules given: <rules or "none">. Trigger: <trigger>.
> Write `brief.md` (problem; every non-removed rule and fixed requirement in scope as `- <id> – <text>`; constraints: `Origin: user` decisions of kept layers and `layers/tech` and fixed requirements no variant may contradict; 3–5 change scenarios S1…), then up to <maxVariants> genuinely different variants `variant-a.json` … in the variant format of your instructions. No near-duplicates; fewer variants when there are fewer real options. A variant that replaces a `layers/tech` decision lists it in `supersedes`. Keep each variant under 150 lines and the brief under 100. No code.

Then run `sdd-amber arch metrics <id> --json`.

**`repair`** (once) — start a fresh `sdd-amber:amber-architect` agent with the same task plus: "Repair: the following problems excluded every variant: <next.problems>. Fix the brief or the variants; do not lower the scope." Then `sdd-amber arch metrics <id> --json` again.

**`judge`** — for every entry in `next.pending` start a **fresh** `sdd-amber:amber-judge` agent (model `entry.model`; passes 1 and 2 may run in parallel) with this task:
> Pass <entry.pass>. Read only these files, in this order: <entry.inputs, one per line>. Score the variants in the order <entry.order> with the rubric. Write `<next.folder>/<entry.output>` with `"pass": <entry.pass>` and `"order": <entry.order>`. Do not read code or other blueprint files.

If `entry.rerun` is true, add: "Your previous file was rejected: <the problems printed by arch score>. Cite only names that exist in the variant you score; K5, K6 and K8 stay within one point of the anchors in metrics.json."
When all judges returned, run `sdd-amber arch score <id> --json`.
- `rejected` → the CLI moved the file aside; `next` lists the pass again with `rerun: true` (one re-run per pass).
- `thirdPassNeeded` → `next.pending` has pass 3 (order b, c, a or b, a; the `architect` model). Run it, then `arch score` again.

**`record`** — run `sdd-amber arch record <id> --json`. It writes `result.md`, the decision record in `layers/tech` (with supersede links) and the `architecture` audit event.

**`blocked`** — stop the loop. The CLI already wrote an inbox item (`next.inbox`). Do not try further repairs.

## Step 3 — finish
1. Summary (a few lines): the winner and its title, the final score of every variant (excluded ones with the reason), whether the passes agreed, the tie-break if one was used, the path of the decision record and of `result.md`. For `blocked`: the reason and the inbox item, and the next step `/sdd-amber:resolve`.
2. If Claude started the comparison during a feature, continue that feature with the winner's decision now, without asking.
3. Write the machine-readable result:
   `sdd-amber last-run --skill architect --result <ok|blocked> --summary "<summary>" --changed <decision path> <result.md path> <event path>`
4. End with the next step as a concrete command (for example the feature work that continues, or `/sdd-amber:resolve` when blocked).

## Notes
- The judges see only the rubric, the brief, the surviving variants and `metrics.json`. Never give them code, specs or this conversation.
- Only one viable variant → `arch metrics` goes straight to `record` ("no real alternative"); do not start judges.
- An interrupted comparison continues from its state: run this skill again (or the next trigger does) and follow `next`.
- In a rebuild, phase 1 runs the same procedure through the rebuild's own steps; this skill is not used there.
