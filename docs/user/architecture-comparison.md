# Architecture comparison

For a change that is hard to undo, sdd-amber compares architecture variants before anything is built. A strong model designs the variants. A script measures them. A second model scores them in two passes. The best one becomes a decision record. You are never asked.

## When it runs: triggers T1-T5

Claude checks the triggers before it writes rules or code. They are also printed in the managed block of `.amber/README.md`.

| ID | Trigger |
|---|---|
| T1 | The change would supersede or contradict a non-superseded decision in `layers/tech`. |
| T2 | A new external dependency of architectural weight: a framework, a database or other storage, a message broker, an external service, a new runtime or language. A small utility library does not count. |
| T3 | The change touches the code of 3 or more areas at once (`architecture.areaSpread`). |
| T4 | Persisted data (`data/`) or a contract (`api/`, `integrations/`) changes incompatibly. |
| T5 | A new top-level module or layer, or changed communication between modules (for example synchronous calls replaced by events). |

Example: the club wants to send mails when a member moves up the waiting list. That is a new external service (T2) and touches `events` and `members` and `integrations`.

**No comparison when**

- you prescribed the solution literally ("use PostgreSQL"). It is recorded as a decision with origin `user`, without variants.
- a decision with origin `user` in `layers/tech` already settles it.
- the same topic had a comparison less than 30 days ago whose winner still applies.

You can start one any time: `/sdd-amber:architect <topic>`. The rebuild runs one as part of phase 1 when `layers/tech` is free.

## The procedure

```mermaid
flowchart TD
  T["trigger T1-T5, a rebuild with free technology,<br/>or architect"] --> N["arch new: folder with brief.md"]
  N --> D["architect agent: brief, change scenarios,<br/>up to 3 variants"]
  D --> M["arch metrics: structure facts, knock-out K1<br/>(metrics.json)"]
  M -- "all variants fail K1: repair once" --> D
  M -- "still no variant" --> X["blocked"]
  M -- "only one variant left" --> R
  M --> J1["judge pass 1: order a, b, c<br/>(scores-1.json)"]
  J1 --> J2["judge pass 2: fresh agent, order c, b, a<br/>(scores-2.json)"]
  J2 --> S{"arch score:<br/>same winner?"}
  S -- "no" --> J3["judge pass 3: strong model<br/>(scores-3.json)"]
  J3 --> R["arch record: result.md,<br/>decision record, audit event"]
  S -- yes --> R
  classDef user fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef auto fill:#dcfce7,stroke:#15803d,color:#111827
  classDef stop fill:#fee2e2,stroke:#b91c1c,color:#111827
  class T,N,D,M,J1,J2,J3,R auto
  class X stop
```

Everything runs without you.

The CLI keeps the state in `state.json` in the comparison folder, so an interrupted comparison continues with the next trigger or `/sdd-amber:architect`.

If only one viable variant exists, the judging is skipped, and the decision records "no real alternative".

## The criteria K1-K8

K1 is a gate. K2 to K8 are scored from 1 to 5. The judge uses 2 and 4 between the anchors.

| ID | Criterion | 1 | 3 | 5 | Weight |
|---|---|---|---|---|---|
| K1 | Requirement coverage | knock-out, not scored | | | gate |
| K2 | Coupling | many direct, synchronous dependencies; components reach into each other's data | moderate dependencies, some shared data | few dependencies, through narrow interfaces | 15 |
| K3 | Cohesion | components mix unrelated responsibilities | mostly clear, a few mixed | every component has one clear responsibility | 15 |
| K4 | Complexity | far more components, interfaces and connections than needed | somewhat more than needed | the smallest structure that covers the rules cleanly | 15 |
| K5 | Dependency structure | cycles, or several layer violations | no cycles, one or two layer violations | no cycles, no layer violations | 10 |
| K6 | Change effort | typical scenarios touch many components | two or three components | one component | 20 |
| K7 | Testability | only testable together or through the UI | most components testable in isolation | every component testable in isolation | 15 |
| K8 | Build effort | many new components and interfaces | a moderate number | few new components and interfaces | 10 |

**K1, the knock-out.** Every non-removed rule and fixed requirement in scope must be assigned to a component. A variant that leaves one out is excluded before judging. Judges also report any variant that contradicts a constraint (a decision with origin `user`, or a fixed requirement).

**Anchors for K5, K6 and K8.** These follow the script's metrics. The judge may deviate by one point at most, with a reason. A bigger deviation makes the CLI reject the whole score file.

- K5: a cycle, or three or more layer violations: 1. One or two violations: 3. None: 5.
- K6: average number of touched components per scenario: up to 1: 5. Up to 1.5: 4. Up to 3: 3. Up to 4: 2. More: 1.
- K8: new components plus new interfaces: up to 2: 5. Up to 4: 4. Up to 7: 3. Up to 10: 2. More: 1.

K2, K3, K4 and K7 are the judge's judgment.

**Evidence.** Each score has one or two sentences that name concrete parts of the variant, for example "`BillingExport` calls `FeeCalculator`, `MemberStore` and `BankClient` directly." The CLI checks that each name in backticks exists in that variant. A name from another variant is rejected. A rejected file is rejected as a whole, and the judge runs once more.

## Weights and the decision

Weights are in `amber.json` under `architecture.weights`. Any non-negative integers work, because the score is divided by their sum. The defaults are in the table.

- Per pass and variant: weighted score = sum(weight x score) / sum(weights). The scale is 1 to 5.
- The final score is the average of the passes.
- **Agreement:** the two passes agree when they have the same winner. If they disagree, a third pass runs with the strong `architect` model, with the variants in the order b, c, a. The final score then averages all three passes.
- **Ties:** variants whose final score is within `architecture.tieMargin` (default 0.25) of the best are tied. The CLI prefers, in this order: no cycles and no layer violations, the lower build effort, the lower average scenario count. If still tied, variant `a`.

The pass order is swapped on purpose. Models tend to favor what they read first or last. Averaging two orders cancels most of that.

## Reading result.md

`result.md` is in the comparison folder. It shows:

- the topic and the trigger,
- every variant with its summary,
- the scores per criterion and pass, each with its evidence,
- the metrics (components, interfaces, cycles, layer violations, scenario averages),
- whether the passes agreed, and whether a tie-break was used and which,
- the winner and the link to the decision record.

The decision record in `layers/tech` carries the winner, the scores, and the rejected variants under "Alternatives considered". If it supersedes an older decision, the links are set. An `architecture` audit event records the question and the result. See [traceability.md](traceability.md).

`sdd-amber arch status A00001` shows the state at any time.

## Models and cost

| Role | `amber.json` key | Default | Why |
|---|---|---|---|
| Designing variants | `models.architect` | `opus` | Decides the quality of the options. Runs once. |
| Judging, passes 1 and 2 | `models.judge` | `sonnet` | A structured task (rubric, metrics, evidence rule). A different model than the designer reduces self-preference. |
| Pass 3, only on disagreement | `models.architect` | `opus` | The expensive model judges only when the cheap passes disagree. |

Judges never read code or the whole blueprint. They read the rubric, the brief (about 100 lines), the variants (about 150 lines each) and the metrics. A comparison therefore costs little compared with the feature it protects. In a rebuild, set the models in `rebuild.md` (see [workflow-rebuild.md](workflow-rebuild.md)).
