# E00012 – Build the implement area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: implement
- Rules: implement-1, implement-2, implement-3, implement-4, implement-5, implement-6, implement-7, implement-8, implement-9, implement-10, implement-11, implement-12, implement-13, implement-14, implement-15, implement-16, implement-17, implement-18, implement-19
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the implement area of the plugin: the skill `/sdd-amber:implement` is the explicit 'now build it' command.

## Business reason
Nothing may be built from an unclear or inconsistent state, and nothing may collide with other runs. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00012.R1 | A run starts only when validation passes, the project commands are trusted, no rebuild is in progress, no unanswered question concerns a rule in scope, and a test command is configured. | see business reason | prompt | implement-1 |
| E00012.R2 | A run starts only when every rule in scope belongs to a feature event whose readiness check passed; rules planned directly by a prompt are accepted. | see business reason | prompt | implement-2 |
| E00012.R3 | Without arguments the scope is all planned rules of ready features; the arguments `--area`, `--feature` and a list of rule IDs narrow it. | see business reason | prompt | implement-3 |
| E00012.R4 | The areas are ordered by dependency and the run state is written to `.amber/.state/implement-state.json`. | see business reason | prompt | implement-4 |
| E00012.R5 | Starting without arguments resumes an existing paused run. | see business reason | prompt | implement-5 |
| E00012.R6 | A failed precondition stops the start with a clear message and changes nothing. | see business reason | prompt | implement-6 |
| E00012.R7 | For each area the tests are written first and the red gate requires that every rule in scope has a tagged test, that none of these tests passes and that no previously passing tagged test fails. | see business reason | prompt | implement-7 |
| E00012.R8 | After the red gate the new test files are added to `.lock-tests`. | see business reason | prompt | implement-8 |
| E00012.R9 | The green gate requires that all tagged tests of the rules in scope pass, that nothing regressed and that locked test files are unchanged. | see business reason | prompt | implement-9 |
| E00012.R10 | The promote step sets only rules with green tests to implemented, using the same promotion as a manual change. | see business reason | prompt | implement-10 |
| E00012.R11 | After all areas the documentation is updated according to the documentation layer, the gate requires tests still green, and the run's lock entries are removed before the run is set to done. | see business reason | prompt | implement-11 |
| E00012.R12 | During a run the skill asks no question; when an agent meets a point the rules do not settle, it chooses the reading closest to the rule text, records it in `inbox/implement-assumption-<date>.md` and continues. | see business reason | prompt | implement-12 |
| E00012.R13 | After the configured number of failed attempts in an area, the area is marked blocked, its rules stay planned, an inbox item explains why, and the run continues with the next area. | see business reason | prompt | implement-13 |
| E00012.R14 | The run can be paused, resumed and aborted from the command line; abort ends the run, removes this run's lock entries and leaves all rules as they are. | see business reason | prompt | implement-14 |
| E00012.R15 | While a run is running, only the agent named by the next-step command may write files. | see business reason | prompt | implement-15 |
| E00012.R16 | The run's progress is written to `.amber/progress.json` as described for runs in general. | see business reason | prompt | implement-16 |
| E00012.R17 | The final summary lists the rules now implemented, blocked areas, the assumptions written and the features whose status changed. | see business reason | prompt | implement-17 |
| E00012.R18 | If the session ends before the run is done, starting the skill without arguments resumes the run from its state file. | see business reason | prompt | implement-18 |
| E00012.R19 | Before every start or resume the skill tries to write the guard self-test file; when that file exists afterwards, the hooks are not active, so the run deletes it and does not start. | see business reason | prompt | implement-19 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| implement-1 | A run starts only when validation passes, the project commands are trusted, no rebuild is in progress, no unanswered question concerns a rule in scope, and a test command is configured. |
| implement-2 | A run starts only when every rule in scope belongs to a feature event whose readiness check passed; rules planned directly by a prompt are accepted. |
| implement-3 | Without arguments the scope is all planned rules of ready features; the arguments `--area`, `--feature` and a list of rule IDs narrow it. |
| implement-4 | The areas are ordered by dependency and the run state is written to `.amber/.state/implement-state.json`. |
| implement-5 | Starting without arguments resumes an existing paused run. |
| implement-6 | A failed precondition stops the start with a clear message and changes nothing. |
| implement-7 | For each area the tests are written first and the red gate requires that every rule in scope has a tagged test, that none of these tests passes and that no previously passing tagged test fails. |
| implement-8 | After the red gate the new test files are added to `.lock-tests`. |
| implement-9 | The green gate requires that all tagged tests of the rules in scope pass, that nothing regressed and that locked test files are unchanged. |
| implement-10 | The promote step sets only rules with green tests to implemented, using the same promotion as a manual change. |
| implement-11 | After all areas the documentation is updated according to the documentation layer, the gate requires tests still green, and the run's lock entries are removed before the run is set to done. |
| implement-12 | During a run the skill asks no question; when an agent meets a point the rules do not settle, it chooses the reading closest to the rule text, records it in `inbox/implement-assumption-<date>.md` and continues. |
| implement-13 | After the configured number of failed attempts in an area, the area is marked blocked, its rules stay planned, an inbox item explains why, and the run continues with the next area. |
| implement-14 | The run can be paused, resumed and aborted from the command line; abort ends the run, removes this run's lock entries and leaves all rules as they are. |
| implement-15 | While a run is running, only the agent named by the next-step command may write files. |
| implement-16 | The run's progress is written to `.amber/progress.json` as described for runs in general. |
| implement-17 | The final summary lists the rules now implemented, blocked areas, the assumptions written and the features whose status changed. |
| implement-18 | If the session ends before the run is done, starting the skill without arguments resumes the run from its state file. |
| implement-19 | Before every start or resume the skill tries to write the guard self-test file; when that file exists afterwards, the hooks are not active, so the run deletes it and does not start. |

## Assumptions
None.
