# Workflow: daily development

This is how you add and change behavior once the blueprint exists. It starts with a file, `requests.md`, where your wishes go.

## Where wishes go: requests.md

`.amber/inbox/requests.md` is a plain file for your wishes. It is created by `init` and looks like this:

```
# Requests

<!-- Write new features, changes or corrections below this line, in your own words.
     Several wishes are fine. Then run /sdd-amber:resolve.
     This file is emptied again once its content has been taken over. -->
```

Write below the comment, in your own words. Several wishes are fine, and they may repeat or contradict each other. Example:

```
Families with three or more members should get 20% off their yearly fee.
Children count as family members. We lost families because it got too expensive.
```

You can also say it to Claude ("put a family discount into the inbox"), or add a note file to `.amber/inbox/` by hand.

## Step 1: resolve clarifies the wish

```
/sdd-amber:resolve
```

`resolve` first takes over `requests.md` (it becomes `request-<date>-<n>.md`, and `requests.md` is reset). Then it clarifies the feature. Clarifying means:

1. The wish is split into **atomic requirements**: one checkable expectation each, in new words.
2. Each requirement is checked against the **readiness check**:

| # | The rule must say |
|---|---|
| 1 | the expected result, with concrete values (amounts, limits, formats, texts) |
| 2 | the inputs, and what triggers the behavior |
| 3 | error and edge behavior (invalid input, empty data, limits) |
| 4 | permissions and roles, where the area has any |
| 5 | how it interacts with existing rules (order, priority) |
| 6 | the effect on stored data and contracts, including migration |
| 7 | enough to write a behavior test without asking anyone |
| 8 | whether an architecture trigger applies (then a comparison runs now) |
| 9 | the business reason (a missing reason is recorded as `not stated`, and is not a question) |

3. For every open point it looks for a **defensible default** that follows from existing rules and the obvious intent. Defaults are written into the rules and listed in the audit event under `Readiness`. They need no question.
4. Where no default follows, it picks the best option itself. Your newer wish replaces an older rule, stored data gets a compatible solution or a migration, and a hard structural choice goes to an [architecture comparison](architecture-comparison.md). It asks only for a fact or a literal text that nobody but you can know.

**If no question is needed, the feature is applied in the same round, without confirmation.** The rules are written as `planned` and the request is recorded in the audit trail (E00002 in the example). If questions are needed, only those are asked. Answer them in `.amber/inbox/questions.md` and run `/sdd-amber:resolve` again. Set `resolve.confirmFeatures` to `true` in `amber.json` if you want a confirmation of every feature first.

`resolve` builds nothing.

## Step 2: implement builds it

```
/sdd-amber:implement
```

`implement` builds all planned rules of ready features. Narrow it with `--area fees`, `--feature E00002` or rule IDs (`fees-7 fees-8`).

### Waiting wishes: resolve runs first

You can skip step 1. `implement` without arguments looks into the inbox and starts `resolve` itself when something new waits there:

| You type | In the inbox | What happens |
|---|---|---|
| `/sdd-amber:implement` | a new wish or an answered question | `resolve`, then build |
| `/sdd-amber:implement` | nothing new (empty, open questions, or findings of `review` and `extract`) | build |
| `/sdd-amber:implement --area fees` (or a feature, or rule IDs) | anything | build only that; waiting wishes are named in the summary |
| `/sdd-amber:implement` with a paused, blocked or interrupted run | anything | continue the run; waiting wishes are named in the summary |
| `/sdd-amber:resolve` | anything | `resolve` only, nothing is built |

- **Want to read the rules before they are built?** Run `/sdd-amber:resolve` alone, read them, then run `implement`. Correcting a sentence is cheaper than correcting code. There is no setting for this.
- **A question came up?** It is written into `questions.md`. Rules it is about are left out, everything else is built. Answer it and run `implement` again.
- **A half-written wish** in `requests.md` counts as a wish. Finish it first, or build with a scope such as `--area fees`.
- The summary at the end names the choices `resolve` made, so that you can correct them with a new note.

### The build

It asks you nothing. For each area, in dependency order:

```
 red     tests are written for the rules, tagged with the rule ID, and must FAIL
 green   code is written until they pass; test files are locked
 promote the CLI sets the rules to implemented, only where tests pass
```

The whole run with its loops:

```mermaid
flowchart TD
  S["implement"] --> ST["0 setup: check scope and test command"]
  ST --> RED["2 red: write tests that must fail"]
  RED --> RG{"gate"}
  RG -- "failed: try again" --> RED
  RG -- passed --> GR["3 green: write the code"]
  GR --> GG{"gate"}
  GG -- "failed: try again" --> GR
  GG -- passed --> PR["4 promote: rules become implemented"]
  RG -- "3 attempts failed" --> BL["area blocked:<br/>rules stay planned"]
  GG -- "3 attempts failed" --> BL
  PR --> MORE{"another area?"}
  BL --> MORE
  MORE -- yes --> RED
  MORE -- no --> TO["tools: only when a preset<br/>still has open setup commands"]
  TO --> DO["5 docs"]
  DO --> RV["6 review: a fresh agent looks at the code"]
  RV --> RQ{"new findings and<br/>rounds left?"}
  RQ -- yes --> FX["7 fix"]
  FX --> RV
  RQ -- no --> DN["done"]
  DN -- "no area blocked" --> RL["release starts by itself"]
  classDef user fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef auto fill:#dcfce7,stroke:#15803d,color:#111827
  classDef stop fill:#fee2e2,stroke:#b91c1c,color:#111827
  class S user
  class ST,RED,GR,PR,TO,DO,RV,FX,DN,RL auto
  class BL stop
```

After all areas, the docs are updated according to `layers/docs`. Where a point is unclear, the agents follow the rule text most literally and write down the assumption. When the run ends, the CLI turns these notes into a decision record with origin `ai` ("Best-practice assumptions made while building <area>") and archives the notes, so they never come back as questions. Then an **independent review loop** runs (D00116): a fresh reviewer checks the code of the run and writes its findings to `.amber/.state/review/` (not to the inbox, so there is nothing for you to answer). New findings of severity high or medium go to one fix step, then the reviewer looks again; at most `implement.reviewRounds` rounds (default 2, `0` switches it off). A finding is sent to a fix only once, so the loop cannot run forever. The reviewer also checks the planned rules that tests cannot prove (`Verify: review`, for example the language, the program name, the linting and docs rules); those it confirmed with a place in the project and without an open finding become `implemented` at the end. It names such a place for every rule of the run, and only for these, so a small feature needs only a short review. If an installed preset still has setup commands that never ran (typically `linting` installed before the language was known), the run first gets a `tools` step: the tools are installed, the project lint check must pass, then lint on edit is switched on. Whatever is still open at the end becomes one decision with status `shortcut` (known debt) in the decision index; `progress.json` and `status` show the round and the open, fixed and unresolved findings. At the end of a finished run the `release` skill runs by itself and stamps the version and the changelog. It stops when a requirement of these features is not proven yet, see [traceability.md](traceability.md#question-3-is-everything-i-asked-for-built-and-proven).

If an area fails after `rebuild.maxAttempts` attempts (default 3), it is marked blocked, its rules stay `planned`, an inbox item explains why, and the run continues with the next area.

While the run is active, only the agent named by the CLI writes files. The Stop hook keeps the loop going as long as it makes progress. See [configuration.md](configuration.md#hooks-and-their-switches).

### Resume

If the session closes or the run stops, type `/sdd-amber:implement` again, without arguments. The run continues from its state file. The session start line tells you when a run is paused:

```
sdd-amber: implement paused: run /sdd-amber:implement to resume
```

Pause by hand with `sdd-amber implement pause` when you want to edit files yourself. Abort with `sdd-amber implement abort`.

## When to prompt directly instead

For small, clear changes, just ask Claude. This is **path A**.

| | Path A: direct prompt | Path B: requests.md, resolve, implement |
|---|---|---|
| Good for | small, clear features | larger features, anything with open questions |
| Questions | never asked; Claude assumes reasonably and records the assumption in the inbox | all asked before building, in one place |
| Spec and audit | written by Claude right away | written by `resolve` |
| Build | in the same conversation | by `implement`, without questions |
| Context | your conversation grows | each step has a fresh agent |

Both end the same way: rules `implemented`, tests tagged, audit event written.

## The threshold: when the full workflow applies

The full workflow (rule `planned`, tests red, code green, `promote`) costs time. It applies only where it protects behavior.

| Change | Workflow |
|---|---|
| A rule or fixed requirement in `behavior/` is added, replaced or removed | Full workflow. |
| A bug fix where the code violates an existing rule | Light: one tagged test that shows the bug (red), then the fix (green). No rule change. |
| A layer rule changes (design, copy, docs, operations, linting) | Rule in the layer spec, decision if a choice was made. No red tests; these use `Verify: review`. |
| A technology choice in `layers/tech` | Decision record. Comparison only if a trigger T1-T5 applies. |
| Refactoring, renaming, performance work without a rule, dependency updates, formatting, comments, tests only, docs | No workflow. Claude ends its answer with `Blueprint unchanged: <reason>`. |

Doubt? Ask the litmus question about the observable result. If what users observe changes, it is behavior.

### Blueprint unchanged:

When you refactor, Claude ends its answer with a line such as:

```
Blueprint unchanged: pure refactoring, observable behavior is the same.
```

The Stop hook looks for the phrase `Blueprint unchanged:`. Without it, and with edited code in an area whose blueprint was not touched, the hook asks Claude once to check. Edits to tests, docs and files outside any area never trigger a reminder.

## Notes and findings

Write notes into `.amber/inbox/` at any time, or tell Claude. A note that is a clear instruction needs no question. A new rule replaces an old one: the old rule is struck through, the new one gets a new ID, and a decision links them.

## Check progress

```
/sdd-amber:status
```

Real output for the example (`examples/club-manager`, work on a copy):

```
Next action: answer-questions - Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve.

Area          planned  impl  short  removed  review  no test  no why  not stated
fees          2        7     0      1        1       2        0       2
...
Features: done 0, partial 1, planned 0, dropped 0
  E00002 Family discount [partial]
```

Here the family discount is `partial`: `fees-7` and `fees-8` are still planned. See [traceability.md](traceability.md).

## Review and release

Every implement run already ends with an automatic review loop (see Step 2). For a review of the whole project, run `/sdd-amber:review`, then `/sdd-amber:resolve` for its findings. To ship, run `/sdd-amber:release`. See [skills-reference.md](skills-reference.md).
