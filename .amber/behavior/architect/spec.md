# Architect

<!-- amber:area id=architect -->

## Purpose
The skill `/sdd-amber:architect` designs up to three variants for a hard-to-undo change, measures them by script, has them scored by a judge in two passes and turns the winner into a decision record. It serves any session where an architecture trigger applies, and the rebuild's architecture phase.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| architect-1 | A comparison starts when the change would supersede or contradict a non-superseded technology decision (T1). | implemented | unreleased | review | D00032 |
| architect-2 | A comparison starts when the change adds an external dependency of architectural weight: a framework, database or other storage, message broker, external service, new runtime or programming language (T2). | implemented | unreleased | review | — |
| architect-3 | A comparison starts when the change touches the code of at least the configured number of areas at once (default 3) (T3). | implemented | unreleased | review | — |
| architect-4 | A comparison starts when persisted data or a contract would change incompatibly with existing data or consumers (T4). | implemented | unreleased | review | — |
| architect-5 | A comparison starts when the change introduces a new top-level module or layer or changes the communication between existing ones (T5). | implemented | unreleased | review | — |
| architect-6 | No comparison runs when the user prescribed the solution literally; instead a decision with origin user and an architecture event stating 'prescribed by the user' are recorded. | implemented | unreleased | review | — |
| architect-7 | No comparison runs when an existing decision with origin user already settles the question, or when the same topic has a comparison from less than 30 days ago whose winner still applies. | implemented | 0.1.0 | test | — |
| architect-8 | Claude starts the comparison on its own when a trigger applies and continues the feature with the winner's decision afterwards, without asking the user. | implemented | unreleased | review | — |
| architect-9 | The skill asks the user nothing and ends with the winner, the scores of all variants and the path of the decision record. | implemented | unreleased | review | — |
| architect-10 | A comparison gets the next comparison ID (five digits) with a folder containing the brief and the state, and the models to use are printed. | implemented | 0.1.0 | test | — |
| architect-11 | The brief states the problem, the rules and fixed requirements in scope, the constraints and three to five change scenarios. | implemented | 0.1.0 | test | — |
| architect-12 | The designer writes at most the configured number of variants (1 to 3), fewer when there are fewer genuinely different options, and no near-duplicates. | implemented | 0.1.0 | test | — |
| architect-13 | With only one viable variant the judging steps are skipped and the decision records 'no real alternative'. | implemented | 0.1.0 | test | — |
| architect-14 | A variant is excluded when a non-removed rule or fixed requirement in scope is assigned to no component. | implemented | 0.1.0 | test | — |
| architect-15 | When all variants are excluded, the designer gets one repair attempt with the list of uncovered rules; if they fail again the comparison ends as blocked and an inbox item is written. | implemented | 0.1.0 | test | — |
| architect-16 | The metrics are computed by the command line: counts of components, interfaces and dependencies, fan-in and fan-out, new components and interfaces, dependency cycles, layer violations, touched components per scenario and the ratio of components to rules in scope. | implemented | 0.1.0 | test | — |
| architect-17 | A variant file is limited to about 150 lines of content and the brief to about 100. | implemented | 0.1.0 | test | — |
| architect-18 | The judges read only the rubric, the brief, the surviving variants and the metrics, never code or the whole blueprint. | implemented | unreleased | review | — |
| architect-19 | The rubric has the criteria coupling, cohesion, complexity, dependency structure, change effort, testability and build effort on a scale of 1 to 5, with requirement coverage as a knock-out and not scored. | implemented | unreleased | review | D00033 |
| architect-20 | The default weights are 15, 15, 15, 10, 20, 15 and 10 for the criteria above, configurable as non-negative integers. | implemented | 0.1.0 | test | — |
| architect-21 | Each score carries one or two sentences of evidence naming components, interfaces or dependencies of the variant. | implemented | 0.1.0 | test | — |
| architect-22 | A score file in which a cited name does not exist in the variant is rejected and the judge is run again once. | implemented | 0.1.0 | test | — |
| architect-23 | Dependency structure, change effort and build effort follow the computed metrics, and the judge may deviate by at most one point and must say why. | implemented | 0.1.0 | test | — |
| architect-24 | The weighted score of a variant in one pass is the sum of weight times score divided by the sum of the weights, and its final score is the average over the passes. | implemented | 0.1.0 | test | — |
| architect-25 | The second judging pass receives the same input with the variants in reverse order and is run by a fresh agent. | implemented | 0.1.0 | test | — |
| architect-26 | The passes agree when they have the same winner; otherwise a third pass runs with the architect model and the order b, c, a, and the final score averages all three passes. | implemented | 0.1.0 | test | D00033 |
| architect-27 | When the two best final scores differ by less than the tie margin (default 0.25), the variant without cycles and layer violations wins, then the lower build effort, then the lower average scenario count, then variant a. | implemented | 0.1.0 | test | — |
| architect-28 | The designer uses the model configured for architect (default opus) and the judges the model configured for judge (default sonnet). | implemented | 0.1.0 | test | — |
| architect-29 | Recording a comparison writes `result.md` with all scores per criterion and pass, the evidence, the metrics, whether the passes agreed and the tie-break used. | implemented | 0.1.0 | test | — |
| architect-30 | Recording creates a decision record in the technology layer with the winner, the scores and the rejected variants under alternatives considered, with origin user only when the user started the comparison and the winner matches their stated preference, and links the comparison folder. | implemented | 0.1.0 | test | — |
| architect-31 | When the winner supersedes an existing technology decision, the supersede links are set. | implemented | 0.1.0 | test | — |
| architect-32 | Recording creates an architecture audit event. | implemented | 0.1.0 | test | — |
| architect-33 | An interrupted comparison continues from its state file with the next `/sdd-amber:architect` or the next trigger. | implemented | 0.1.0 | test | — |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| architect-F1 | The skill is named `architect`, is started as `/sdd-amber:architect`, may also be started by the model, and accepts the optional argument `[topic]`. | implemented | unreleased | test | build-instructions-v2.md section 5.0 and 5.11 |
| architect-F2 | Coverage of requirements is a knock-out criterion, and a variant that fails it is excluded before judging. | implemented | 0.1.0 | test | build-instructions-v2.md section 6.2.2 |
| architect-F3 | The judge scores in two passes with swapped order, and the strong model judges only when the passes disagree. | implemented | 0.1.0 | test | build-instructions-v2.md section 6.2.2 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| architect-1, architect-2, architect-3, architect-4, architect-5, architect-6, architect-7, architect-8, architect-9 | Only hard-to-undo changes deserve the cost of a comparison. | stated | D00032 |
| architect-10, architect-11, architect-12, architect-13, architect-14, architect-15, architect-16, architect-17, architect-18 | Variants must be comparable by script before any model judges them. | stated | D00032 |
| architect-19, architect-20, architect-21, architect-22, architect-23, architect-24, architect-25, architect-26, architect-27, architect-28 | Scores must rest on evidence and be reproducible, and a strong model is needed only where it pays off. | stated | D00033 |
| architect-29, architect-30, architect-31, architect-32, architect-33 | The outcome must be traceable and linked to the decisions it changes. | stated | D00034 |
| architect-F1, architect-F2, architect-F3 | Skill name, the right of the model to start it, and the rubric criteria are user mandates. | stated | D00032 |

## Out of scope
Writing code, comparing code styles, and asking the user to pick a variant.

## Open points
None.
