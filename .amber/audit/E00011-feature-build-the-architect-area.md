# E00011 – Build the architect area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: architect
- Rules: architect-1, architect-2, architect-3, architect-4, architect-5, architect-6, architect-7, architect-8, architect-9, architect-10, architect-11, architect-12, architect-13, architect-14, architect-15, architect-16, architect-17, architect-18, architect-19, architect-20, architect-21, architect-22, architect-23, architect-24, architect-25, architect-26, architect-27, architect-28, architect-29, architect-30, architect-31, architect-32, architect-33
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the architect area of the plugin: the skill `/sdd-amber:architect` designs up to three variants for a hard-to-undo change, measures them by script, has them scored by a judge in two passes and turns the winner into a decision record.

## Business reason
Only hard-to-undo changes deserve the cost of a comparison. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00011.R1 | A comparison starts when the change would supersede or contradict a non-superseded technology decision (T1). | see business reason | prompt | architect-1 |
| E00011.R2 | A comparison starts when the change adds an external dependency of architectural weight: a framework, database or other storage, message broker, external service, new runtime or programming language (T2). | see business reason | prompt | architect-2 |
| E00011.R3 | A comparison starts when the change touches the code of at least the configured number of areas at once (default 3) (T3). | see business reason | prompt | architect-3 |
| E00011.R4 | A comparison starts when persisted data or a contract would change incompatibly with existing data or consumers (T4). | see business reason | prompt | architect-4 |
| E00011.R5 | A comparison starts when the change introduces a new top-level module or layer or changes the communication between existing ones (T5). | see business reason | prompt | architect-5 |
| E00011.R6 | No comparison runs when the user prescribed the solution literally; instead a decision with origin user and an architecture event stating 'prescribed by the user' are recorded. | see business reason | prompt | architect-6 |
| E00011.R7 | No comparison runs when an existing decision with origin user already settles the question, or when the same topic has a comparison from less than 30 days ago whose winner still applies. | see business reason | prompt | architect-7 |
| E00011.R8 | Claude starts the comparison on its own when a trigger applies and continues the feature with the winner's decision afterwards, without asking the user. | see business reason | prompt | architect-8 |
| E00011.R9 | The skill asks the user nothing and ends with the winner, the scores of all variants and the path of the decision record. | see business reason | prompt | architect-9 |
| E00011.R10 | A comparison gets the next comparison ID (five digits) with a folder containing the brief and the state, and the models to use are printed. | see business reason | prompt | architect-10 |
| E00011.R11 | The brief states the problem, the rules and fixed requirements in scope, the constraints and three to five change scenarios. | see business reason | prompt | architect-11 |
| E00011.R12 | The designer writes at most the configured number of variants (1 to 3), fewer when there are fewer genuinely different options, and no near-duplicates. | see business reason | prompt | architect-12 |
| E00011.R13 | With only one viable variant the judging steps are skipped and the decision records 'no real alternative'. | see business reason | prompt | architect-13 |
| E00011.R14 | A variant is excluded when a non-removed rule or fixed requirement in scope is assigned to no component. | see business reason | prompt | architect-14 |
| E00011.R15 | When all variants are excluded, the designer gets one repair attempt with the list of uncovered rules; if they fail again the comparison ends as blocked and an inbox item is written. | see business reason | prompt | architect-15 |
| E00011.R16 | The metrics are computed by the command line: counts of components, interfaces and dependencies, fan-in and fan-out, new components and interfaces, dependency cycles, layer violations, touched components per scenario and the ratio of components to rules in scope. | see business reason | prompt | architect-16 |
| E00011.R17 | A variant file is limited to about 150 lines of content and the brief to about 100. | see business reason | prompt | architect-17 |
| E00011.R18 | The judges read only the rubric, the brief, the surviving variants and the metrics, never code or the whole blueprint. | see business reason | prompt | architect-18 |
| E00011.R19 | The rubric has the criteria coupling, cohesion, complexity, dependency structure, change effort, testability and build effort on a scale of 1 to 5, with requirement coverage as a knock-out and not scored. | see business reason | prompt | architect-19 |
| E00011.R20 | The default weights are 15, 15, 15, 10, 20, 15 and 10 for the criteria above, configurable as non-negative integers. | see business reason | prompt | architect-20 |
| E00011.R21 | Each score carries one or two sentences of evidence naming components, interfaces or dependencies of the variant. | see business reason | prompt | architect-21 |
| E00011.R22 | A score file in which a cited name does not exist in the variant is rejected and the judge is run again once. | see business reason | prompt | architect-22 |
| E00011.R23 | Dependency structure, change effort and build effort follow the computed metrics, and the judge may deviate by at most one point and must say why. | see business reason | prompt | architect-23 |
| E00011.R24 | The weighted score of a variant in one pass is the sum of weight times score divided by the sum of the weights, and its final score is the average over the passes. | see business reason | prompt | architect-24 |
| E00011.R25 | The second judging pass receives the same input with the variants in reverse order and is run by a fresh agent. | see business reason | prompt | architect-25 |
| E00011.R26 | The passes agree when they have the same winner; otherwise a third pass runs with the architect model and the order b, c, a, and the final score averages all three passes. | see business reason | prompt | architect-26 |
| E00011.R27 | When the two best final scores differ by less than the tie margin (default 0.25), the variant without cycles and layer violations wins, then the lower build effort, then the lower average scenario count, then variant a. | see business reason | prompt | architect-27 |
| E00011.R28 | The designer uses the model configured for architect (default opus) and the judges the model configured for judge (default sonnet). | see business reason | prompt | architect-28 |
| E00011.R29 | Recording a comparison writes `result.md` with all scores per criterion and pass, the evidence, the metrics, whether the passes agreed and the tie-break used. | see business reason | prompt | architect-29 |
| E00011.R30 | Recording creates a decision record in the technology layer with the winner, the scores and the rejected variants under alternatives considered, with origin user only when the user started the comparison and the winner matches their stated preference, and links the comparison folder. | see business reason | prompt | architect-30 |
| E00011.R31 | When the winner supersedes an existing technology decision, the supersede links are set. | see business reason | prompt | architect-31 |
| E00011.R32 | Recording creates an architecture audit event. | see business reason | prompt | architect-32 |
| E00011.R33 | An interrupted comparison continues from its state file with the next `/sdd-amber:architect` or the next trigger. | see business reason | prompt | architect-33 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| architect-1 | A comparison starts when the change would supersede or contradict a non-superseded technology decision (T1). |
| architect-2 | A comparison starts when the change adds an external dependency of architectural weight: a framework, database or other storage, message broker, external service, new runtime or programming language (T2). |
| architect-3 | A comparison starts when the change touches the code of at least the configured number of areas at once (default 3) (T3). |
| architect-4 | A comparison starts when persisted data or a contract would change incompatibly with existing data or consumers (T4). |
| architect-5 | A comparison starts when the change introduces a new top-level module or layer or changes the communication between existing ones (T5). |
| architect-6 | No comparison runs when the user prescribed the solution literally; instead a decision with origin user and an architecture event stating 'prescribed by the user' are recorded. |
| architect-7 | No comparison runs when an existing decision with origin user already settles the question, or when the same topic has a comparison from less than 30 days ago whose winner still applies. |
| architect-8 | Claude starts the comparison on its own when a trigger applies and continues the feature with the winner's decision afterwards, without asking the user. |
| architect-9 | The skill asks the user nothing and ends with the winner, the scores of all variants and the path of the decision record. |
| architect-10 | A comparison gets the next comparison ID (five digits) with a folder containing the brief and the state, and the models to use are printed. |
| architect-11 | The brief states the problem, the rules and fixed requirements in scope, the constraints and three to five change scenarios. |
| architect-12 | The designer writes at most the configured number of variants (1 to 3), fewer when there are fewer genuinely different options, and no near-duplicates. |
| architect-13 | With only one viable variant the judging steps are skipped and the decision records 'no real alternative'. |
| architect-14 | A variant is excluded when a non-removed rule or fixed requirement in scope is assigned to no component. |
| architect-15 | When all variants are excluded, the designer gets one repair attempt with the list of uncovered rules; if they fail again the comparison ends as blocked and an inbox item is written. |
| architect-16 | The metrics are computed by the command line: counts of components, interfaces and dependencies, fan-in and fan-out, new components and interfaces, dependency cycles, layer violations, touched components per scenario and the ratio of components to rules in scope. |
| architect-17 | A variant file is limited to about 150 lines of content and the brief to about 100. |
| architect-18 | The judges read only the rubric, the brief, the surviving variants and the metrics, never code or the whole blueprint. |
| architect-19 | The rubric has the criteria coupling, cohesion, complexity, dependency structure, change effort, testability and build effort on a scale of 1 to 5, with requirement coverage as a knock-out and not scored. |
| architect-20 | The default weights are 15, 15, 15, 10, 20, 15 and 10 for the criteria above, configurable as non-negative integers. |
| architect-21 | Each score carries one or two sentences of evidence naming components, interfaces or dependencies of the variant. |
| architect-22 | A score file in which a cited name does not exist in the variant is rejected and the judge is run again once. |
| architect-23 | Dependency structure, change effort and build effort follow the computed metrics, and the judge may deviate by at most one point and must say why. |
| architect-24 | The weighted score of a variant in one pass is the sum of weight times score divided by the sum of the weights, and its final score is the average over the passes. |
| architect-25 | The second judging pass receives the same input with the variants in reverse order and is run by a fresh agent. |
| architect-26 | The passes agree when they have the same winner; otherwise a third pass runs with the architect model and the order b, c, a, and the final score averages all three passes. |
| architect-27 | When the two best final scores differ by less than the tie margin (default 0.25), the variant without cycles and layer violations wins, then the lower build effort, then the lower average scenario count, then variant a. |
| architect-28 | The designer uses the model configured for architect (default opus) and the judges the model configured for judge (default sonnet). |
| architect-29 | Recording a comparison writes `result.md` with all scores per criterion and pass, the evidence, the metrics, whether the passes agreed and the tie-break used. |
| architect-30 | Recording creates a decision record in the technology layer with the winner, the scores and the rejected variants under alternatives considered, with origin user only when the user started the comparison and the winner matches their stated preference, and links the comparison folder. |
| architect-31 | When the winner supersedes an existing technology decision, the supersede links are set. |
| architect-32 | Recording creates an architecture audit event. |
| architect-33 | An interrupted comparison continues from its state file with the next `/sdd-amber:architect` or the next trigger. |

## Assumptions
None.
