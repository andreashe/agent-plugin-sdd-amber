# E00010 – Build the rebuild area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: rebuild
- Rules: rebuild-1, rebuild-2, rebuild-3, rebuild-4, rebuild-5, rebuild-6, rebuild-7, rebuild-8, rebuild-9, rebuild-10, rebuild-11, rebuild-12, rebuild-13, rebuild-14, rebuild-15, rebuild-16, rebuild-17, rebuild-18, rebuild-19, rebuild-20, rebuild-21, rebuild-22, rebuild-23, rebuild-24, rebuild-25, rebuild-26, rebuild-27, rebuild-28, rebuild-29, rebuild-30, rebuild-31, rebuild-32, rebuild-33, rebuild-34, rebuild-35, rebuild-36, rebuild-37, rebuild-38, rebuild-39, rebuild-40, rebuild-41, rebuild-42, rebuild-43, rebuild-44, rebuild-45, rebuild-46, rebuild-47, rebuild-48
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the rebuild area of the plugin: the skill `/sdd-amber:rebuild` runs in the target directory and rebuilds the software from the blueprint and behavior tests, not from the old code.

## Business reason
The conversation will be compacted, so the phase logic must live outside the model's memory and nothing may depend on the model's claims. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00010.R1 | The rebuild's current step, attempts and status are held in `.amber/rebuild-state.json`; only the command line moves the state. | see business reason | prompt | rebuild-1 |
| E00010.R2 | The skill loop only asks for the next step, starts the named agent with the named model, and asks the command line to advance. | see business reason | prompt | rebuild-2 |
| E00010.R3 | The main conversation does no rebuild work. | see business reason | prompt | rebuild-3 |
| E00010.R4 | The first request for the next step creates the state from `rebuild.md`. | see business reason | prompt | rebuild-4 |
| E00010.R5 | A rebuild that is interrupted is resumed by starting the skill again in the target directory and continues at the recorded step. | see business reason | prompt | rebuild-5 |
| E00010.R6 | The step order is: setup, architecture variants, judging passes, architecture, optional pause, skeleton, per area tests red then code green, refactor, verification, optional review, documentation, done. | see business reason | prompt | rebuild-6 |
| E00010.R7 | When a step's gate fails, the failure output is handed to the agent in the next attempt and the attempt counter increases. | see business reason | prompt | rebuild-7 |
| E00010.R8 | After the configured number of failed attempts (default 3) a step is blocked. | see business reason | prompt | rebuild-8 |
| E00010.R9 | A blocked code-green step leaves that area's remaining items unchecked and the run continues with the next area; any other blocked step stops the run with status blocked. | see business reason | prompt | rebuild-9 |
| E00010.R10 | Restarting after a blocked stop resumes at the blocked step with the attempt counter reset. | see business reason | prompt | rebuild-10 |
| E00010.R11 | The rebuild can be paused and resumed from the command line. | see business reason | prompt | rebuild-11 |
| E00010.R12 | The rebuild asks no question except at the optional pause after architecture. | see business reason | prompt | rebuild-12 |
| E00010.R13 | The setup step generates `rebuild-progress.md` listing every rule and fixed requirement of every area in build order, every API operation, every golden case and every rule of layers kept, each with an empty checkbox and its check type. | see business reason | prompt | rebuild-13 |
| E00010.R14 | In the setup step a self-test asks to write `.amber/.guard-canary`; the setup gate fails and the run stops with an explanation when that file exists afterwards. | see business reason | prompt | rebuild-14 |
| E00010.R15 | The setup gate also requires that validation passes and `rebuild.md` is complete. | see business reason | prompt | rebuild-15 |
| E00010.R16 | The architecture variants comparison runs when the technology layer is set to free, and otherwise only when filling a gap meets an architecture trigger. | see business reason | prompt | rebuild-16 |
| E00010.R17 | The architecture step writes technology rules and decision records into the technology layer, rewrites free layers to the new truth (old rules removed, old decisions superseded, nothing deleted) and sets paths, test and lint settings, a JUnit test report and the protected test-configuration files in `amber.json`. | see business reason | prompt | rebuild-17 |
| E00010.R18 | The architecture gate requires at least one non-removed technology rule, the settings above, and passing validation; on passing, command trust is recorded for the new commands. | see business reason | prompt | rebuild-18 |
| E00010.R19 | When pause after architecture is on, the run becomes paused with a summary of the technology, module mapping, data migration plan and configured commands, and the user continues by starting the skill again. | see business reason | prompt | rebuild-19 |
| E00010.R20 | The skeleton gate requires that running the test command produces a parseable JUnit report at the configured path, ignoring the exit code; on passing, hashes of the protected files and the test-related settings are stored and protected from then on. | see business reason | prompt | rebuild-20 |
| E00010.R21 | The tests-red gate requires every non-removed rule and fixed requirement of the area that is verified by tests to have at least one tagged test. | see business reason | prompt | rebuild-21 |
| E00010.R22 | The tests-red gate requires that no tagged test of the area is reported as passed after the test run, where a failing, erroring or build-failing test counts as red. | see business reason | prompt | rebuild-22 |
| E00010.R23 | The tests-red gate requires that no tagged test of an earlier area that passed before fails now. | see business reason | prompt | rebuild-23 |
| E00010.R24 | On passing the red gate, a hash of every test file of the area is stored and the files are appended to `.lock-tests`. | see business reason | prompt | rebuild-24 |
| E00010.R25 | The code-green gate requires that all tagged tests of the area pass, that no previously passing tagged test fails, and that the hashes of locked test files and protected files are unchanged. | see business reason | prompt | rebuild-25 |
| E00010.R26 | A rule's checkbox is ticked only by the command line when all tests tagged with the rule pass, and then the rule's original status is restored in its spec. | see business reason | prompt | rebuild-26 |
| E00010.R27 | When the implementer believes a test is wrong, it writes `inbox/rebuild-test-doubt-<area>.md` and moves on without changing the test. | see business reason | prompt | rebuild-27 |
| E00010.R28 | The refactor gate requires all previously ticked tests to pass, unchanged hashes, and success of the project-wide lint command if configured. | see business reason | prompt | rebuild-28 |
| E00010.R29 | A rebuild always uses precise test results. | see business reason | prompt | rebuild-29 |
| E00010.R30 | The verifier checks every rule verified by review, every rule of kept layers and every fixed requirement and writes a verdict of pass, fail or unverified with a one-line reason and evidence per item. | see business reason | prompt | rebuild-30 |
| E00010.R31 | The verification step runs these hard checks: all rules verified by tests have passing tests; test hashes are unchanged since each area's red phase; protected test configuration is unchanged; the API contract matches the exposed API; golden cases produce the expected outputs; every fixed requirement has a passing test or a pass verdict; review verdicts; open test-doubt items and blocked areas; and the source's open inbox items when `inbox-override` is yes. | see business reason | prompt | rebuild-31 |
| E00010.R32 | The verification result is passed when every item is checked and passes, passed-with-unverified when nothing failed but some items could not be checked mechanically, and failed when at least one item fails; the first line of the report states it. | see business reason | prompt | rebuild-32 |
| E00010.R33 | A failed verification counts as a failed attempt, and the implementer receives the list of failures for a repair before verification runs again. | see business reason | prompt | rebuild-33 |
| E00010.R34 | The documentation and review steps start only after a verification result of passed or passed-with-unverified. | see business reason | prompt | rebuild-34 |
| E00010.R35 | The review step passes when a review report from this run exists in the inbox. | see business reason | prompt | rebuild-35 |
| E00010.R36 | The documentation step generates the documentation and the root `README.md` according to the documentation layer and always writes `inbox/rebuild-assumptions-<date>.md`; its gate requires that file, the `README.md`, passing tests and unchanged hashes. | see business reason | prompt | rebuild-36 |
| E00010.R37 | With old code set to reference-only, only the architect agent may read files under the source path; with none nobody may; nobody may ever write there. | see business reason | prompt | rebuild-37 |
| E00010.R38 | When the rebuild finishes the command line creates a rebuild audit event with source path and version, layer choices, models, verification result and a link to the report, sets the status to done and removes `.lock-tests`. | see business reason | prompt | rebuild-38 |
| E00010.R39 | The state, progress and verdict files of a finished rebuild stay as a record, and the clean command moves them to the archive. | see business reason | prompt | rebuild-39 |
| E00010.R40 | The orchestrator's final summary states the verification result, points to the report and tells the user to run `/sdd-amber:resolve`. | see business reason | prompt | rebuild-40 |
| E00010.R41 | `.amber/progress.json` is written atomically by the command line at every state change of a run: start, next, advance, pause, resume and abort, and when the stop hook pauses a run. | see business reason | prompt | rebuild-41 |
| E00010.R42 | The phase list has the same fixed phase IDs and order in every project, and phases a run does not use are listed as skipped. | see business reason | prompt | rebuild-42 |
| E00010.R43 | The list of steps is complete from the start of a run, so the step total does not change, except that a repair attempt adds a step. | see business reason | prompt | rebuild-43 |
| E00010.R44 | Percentages are whole numbers from 0 to 100 computed from finished steps and from completed rules in scope. | see business reason | prompt | rebuild-44 |
| E00010.R45 | Step durations are measured between starting and finishing a step in whole seconds and exclude time spent paused. | see business reason | prompt | rebuild-45 |
| E00010.R46 | The estimate of remaining time is the number of remaining steps times the median duration of finished steps of the same phase, from this run or from earlier runs of the project, with a confidence of low, medium or high; without any basis the estimate is null. | see business reason | prompt | rebuild-46 |
| E00010.R47 | A run is reported as stalled by the status command when it is running but its last update is older than the longest step duration plus 15 minutes. | see business reason | prompt | rebuild-47 |
| E00010.R48 | For more than 2,000 rules the list of rules is omitted from the file and marked as omitted, while the counts remain. | see business reason | prompt | rebuild-48 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| rebuild-1 | The rebuild's current step, attempts and status are held in `.amber/rebuild-state.json`; only the command line moves the state. |
| rebuild-2 | The skill loop only asks for the next step, starts the named agent with the named model, and asks the command line to advance. |
| rebuild-3 | The main conversation does no rebuild work. |
| rebuild-4 | The first request for the next step creates the state from `rebuild.md`. |
| rebuild-5 | A rebuild that is interrupted is resumed by starting the skill again in the target directory and continues at the recorded step. |
| rebuild-6 | The step order is: setup, architecture variants, judging passes, architecture, optional pause, skeleton, per area tests red then code green, refactor, verification, optional review, documentation, done. |
| rebuild-7 | When a step's gate fails, the failure output is handed to the agent in the next attempt and the attempt counter increases. |
| rebuild-8 | After the configured number of failed attempts (default 3) a step is blocked. |
| rebuild-9 | A blocked code-green step leaves that area's remaining items unchecked and the run continues with the next area; any other blocked step stops the run with status blocked. |
| rebuild-10 | Restarting after a blocked stop resumes at the blocked step with the attempt counter reset. |
| rebuild-11 | The rebuild can be paused and resumed from the command line. |
| rebuild-12 | The rebuild asks no question except at the optional pause after architecture. |
| rebuild-13 | The setup step generates `rebuild-progress.md` listing every rule and fixed requirement of every area in build order, every API operation, every golden case and every rule of layers kept, each with an empty checkbox and its check type. |
| rebuild-14 | In the setup step a self-test asks to write `.amber/.guard-canary`; the setup gate fails and the run stops with an explanation when that file exists afterwards. |
| rebuild-15 | The setup gate also requires that validation passes and `rebuild.md` is complete. |
| rebuild-16 | The architecture variants comparison runs when the technology layer is set to free, and otherwise only when filling a gap meets an architecture trigger. |
| rebuild-17 | The architecture step writes technology rules and decision records into the technology layer, rewrites free layers to the new truth (old rules removed, old decisions superseded, nothing deleted) and sets paths, test and lint settings, a JUnit test report and the protected test-configuration files in `amber.json`. |
| rebuild-18 | The architecture gate requires at least one non-removed technology rule, the settings above, and passing validation; on passing, command trust is recorded for the new commands. |
| rebuild-19 | When pause after architecture is on, the run becomes paused with a summary of the technology, module mapping, data migration plan and configured commands, and the user continues by starting the skill again. |
| rebuild-20 | The skeleton gate requires that running the test command produces a parseable JUnit report at the configured path, ignoring the exit code; on passing, hashes of the protected files and the test-related settings are stored and protected from then on. |
| rebuild-21 | The tests-red gate requires every non-removed rule and fixed requirement of the area that is verified by tests to have at least one tagged test. |
| rebuild-22 | The tests-red gate requires that no tagged test of the area is reported as passed after the test run, where a failing, erroring or build-failing test counts as red. |
| rebuild-23 | The tests-red gate requires that no tagged test of an earlier area that passed before fails now. |
| rebuild-24 | On passing the red gate, a hash of every test file of the area is stored and the files are appended to `.lock-tests`. |
| rebuild-25 | The code-green gate requires that all tagged tests of the area pass, that no previously passing tagged test fails, and that the hashes of locked test files and protected files are unchanged. |
| rebuild-26 | A rule's checkbox is ticked only by the command line when all tests tagged with the rule pass, and then the rule's original status is restored in its spec. |
| rebuild-27 | When the implementer believes a test is wrong, it writes `inbox/rebuild-test-doubt-<area>.md` and moves on without changing the test. |
| rebuild-28 | The refactor gate requires all previously ticked tests to pass, unchanged hashes, and success of the project-wide lint command if configured. |
| rebuild-29 | A rebuild always uses precise test results. |
| rebuild-30 | The verifier checks every rule verified by review, every rule of kept layers and every fixed requirement and writes a verdict of pass, fail or unverified with a one-line reason and evidence per item. |
| rebuild-31 | The verification step runs these hard checks: all rules verified by tests have passing tests; test hashes are unchanged since each area's red phase; protected test configuration is unchanged; the API contract matches the exposed API; golden cases produce the expected outputs; every fixed requirement has a passing test or a pass verdict; review verdicts; open test-doubt items and blocked areas; and the source's open inbox items when `inbox-override` is yes. |
| rebuild-32 | The verification result is passed when every item is checked and passes, passed-with-unverified when nothing failed but some items could not be checked mechanically, and failed when at least one item fails; the first line of the report states it. |
| rebuild-33 | A failed verification counts as a failed attempt, and the implementer receives the list of failures for a repair before verification runs again. |
| rebuild-34 | The documentation and review steps start only after a verification result of passed or passed-with-unverified. |
| rebuild-35 | The review step passes when a review report from this run exists in the inbox. |
| rebuild-36 | The documentation step generates the documentation and the root `README.md` according to the documentation layer and always writes `inbox/rebuild-assumptions-<date>.md`; its gate requires that file, the `README.md`, passing tests and unchanged hashes. |
| rebuild-37 | With old code set to reference-only, only the architect agent may read files under the source path; with none nobody may; nobody may ever write there. |
| rebuild-38 | When the rebuild finishes the command line creates a rebuild audit event with source path and version, layer choices, models, verification result and a link to the report, sets the status to done and removes `.lock-tests`. |
| rebuild-39 | The state, progress and verdict files of a finished rebuild stay as a record, and the clean command moves them to the archive. |
| rebuild-40 | The orchestrator's final summary states the verification result, points to the report and tells the user to run `/sdd-amber:resolve`. |
| rebuild-41 | `.amber/progress.json` is written atomically by the command line at every state change of a run: start, next, advance, pause, resume and abort, and when the stop hook pauses a run. |
| rebuild-42 | The phase list has the same fixed phase IDs and order in every project, and phases a run does not use are listed as skipped. |
| rebuild-43 | The list of steps is complete from the start of a run, so the step total does not change, except that a repair attempt adds a step. |
| rebuild-44 | Percentages are whole numbers from 0 to 100 computed from finished steps and from completed rules in scope. |
| rebuild-45 | Step durations are measured between starting and finishing a step in whole seconds and exclude time spent paused. |
| rebuild-46 | The estimate of remaining time is the number of remaining steps times the median duration of finished steps of the same phase, from this run or from earlier runs of the project, with a confidence of low, medium or high; without any basis the estimate is null. |
| rebuild-47 | A run is reported as stalled by the status command when it is running but its last update is older than the longest step duration plus 15 minutes. |
| rebuild-48 | For more than 2,000 rules the list of rules is omitted from the file and marked as omitted, while the counts remain. |

## Assumptions
None.
