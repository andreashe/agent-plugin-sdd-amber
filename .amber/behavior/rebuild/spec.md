# Rebuild

<!-- amber:area id=rebuild -->

## Purpose
The skill `/sdd-amber:rebuild` runs in the target directory and rebuilds the software from the blueprint and behavior tests, not from the old code. A command-line state machine decides every step and every gate. This area also covers the shared run engine behind `progress.json`, which `implement` reuses.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| rebuild-1 | The rebuild's current step, attempts and status are held in `.amber/rebuild-state.json`; only the command line moves the state. | implemented | 0.1.0 | test | D00027 |
| rebuild-2 | The skill loop only asks for the next step, starts the named agent with the named model, and asks the command line to advance. | implemented | 0.1.0 | test | — |
| rebuild-3 | The main conversation does no rebuild work. | implemented | unreleased | review | — |
| rebuild-4 | The first request for the next step creates the state from `rebuild.md`. | implemented | 0.1.0 | test | — |
| rebuild-5 | A rebuild that is interrupted is resumed by starting the skill again in the target directory and continues at the recorded step. | implemented | 0.1.0 | test | — |
| rebuild-6 | ~~The step order is: setup, architecture variants, judging passes, architecture, optional pause, skeleton, per area tests red then code green, refactor, verification, optional review, documentation, done.~~ | removed | 0.1.0 | test | D00126 |
| rebuild-7 | When a step's gate fails, the failure output is handed to the agent in the next attempt and the attempt counter increases. | implemented | 0.1.0 | test | — |
| rebuild-8 | After the configured number of failed attempts (default 3) a step is blocked. | implemented | 0.1.0 | test | — |
| rebuild-9 | A blocked code-green step leaves that area's remaining items unchecked and the run continues with the next area; any other blocked step stops the run with status blocked. | implemented | 0.1.0 | test | — |
| rebuild-10 | Restarting after a blocked stop resumes at the blocked step with the attempt counter reset. | implemented | 0.1.0 | test | — |
| rebuild-11 | The rebuild can be paused and resumed from the command line. | implemented | 0.1.0 | test | — |
| rebuild-12 | The rebuild asks no question except at the optional pause after architecture. | implemented | 0.1.0 | test | — |
| rebuild-13 | The setup step generates `rebuild-progress.md` listing every rule and fixed requirement of every area in build order, every API operation, every golden case and every rule of layers kept, each with an empty checkbox and its check type. | implemented | 0.1.0 | test | — |
| rebuild-14 | In the setup step a self-test asks to write `.amber/.guard-canary`; the setup gate fails and the run stops with an explanation when that file exists afterwards. | implemented | 0.1.0 | test | — |
| rebuild-15 | The setup gate also requires that validation passes and `rebuild.md` is complete. | implemented | 0.1.0 | test | — |
| rebuild-16 | The architecture variants comparison runs when the technology layer is set to free, and otherwise only when filling a gap meets an architecture trigger. | implemented | 0.1.0 | test | D00032 |
| rebuild-17 | The architecture step writes technology rules and decision records into the technology layer, rewrites free layers to the new truth (old rules removed, old decisions superseded, nothing deleted) and sets paths, test and lint settings, a JUnit test report and the protected test-configuration files in `amber.json`. | implemented | 0.1.0 | test | — |
| rebuild-18 | ~~The architecture gate requires at least one non-removed technology rule, the settings above, and passing validation; on passing, command trust is recorded for the new commands.~~ | removed | 0.1.0 | test | D00138 |
| rebuild-19 | ~~When pause after architecture is on, the run becomes paused with a summary of the technology, module mapping, data migration plan and configured commands, and the user continues by starting the skill again.~~ | removed | 0.1.0 | test | D00124 |
| rebuild-20 | The skeleton gate requires that running the test command produces a parseable JUnit report at the configured path, ignoring the exit code; on passing, hashes of the protected files and the test-related settings are stored and protected from then on. | implemented | 0.1.0 | test | — |
| rebuild-21 | The tests-red gate requires every non-removed rule and fixed requirement of the area that is verified by tests to have at least one tagged test. | implemented | 0.1.0 | test | D00028, D00003 |
| rebuild-22 | The tests-red gate requires that no tagged test of the area is reported as passed after the test run, where a failing, erroring or build-failing test counts as red. | implemented | 0.1.0 | test | D00028 |
| rebuild-23 | The tests-red gate requires that no tagged test of an earlier area that passed before fails now. | implemented | 0.1.0 | test | — |
| rebuild-24 | On passing the red gate, a hash of every test file of the area is stored and the files are appended to `.lock-tests`. | implemented | 0.1.0 | test | — |
| rebuild-25 | The code-green gate requires that all tagged tests of the area pass, that no previously passing tagged test fails, and that the hashes of locked test files and protected files are unchanged. | implemented | 0.1.0 | test | — |
| rebuild-26 | A rule's checkbox is ticked only by the command line when all tests tagged with the rule pass, and then the rule's original status is restored in its spec. | implemented | 0.1.0 | test | — |
| rebuild-27 | When the implementer believes a test is wrong, it writes `inbox/rebuild-test-doubt-<area>.md` and moves on without changing the test. | implemented | 0.1.0 | test | — |
| rebuild-28 | The refactor gate requires all previously ticked tests to pass, unchanged hashes, and success of the project-wide lint command if configured. | implemented | 0.1.0 | test | — |
| rebuild-29 | A rebuild always uses precise test results. | implemented | 0.1.0 | test | — |
| rebuild-30 | The verifier checks every rule verified by review, every rule of kept layers and every fixed requirement and writes a verdict of pass, fail or unverified with a one-line reason and evidence per item. | implemented | 0.1.0 | test | — |
| rebuild-31 | The verification step runs these hard checks: all rules verified by tests have passing tests; test hashes are unchanged since each area's red phase; protected test configuration is unchanged; the API contract matches the exposed API; golden cases produce the expected outputs; every fixed requirement has a passing test or a pass verdict; review verdicts; open test-doubt items and blocked areas; and the source's open inbox items when `inbox-override` is yes. | implemented | 0.1.0 | test | — |
| rebuild-32 | The verification result is passed when every item is checked and passes, passed-with-unverified when nothing failed but some items could not be checked mechanically, and failed when at least one item fails; the first line of the report states it. | implemented | 0.1.0 | test | — |
| rebuild-33 | A failed verification counts as a failed attempt, and the implementer receives the list of failures for a repair before verification runs again. | implemented | 0.1.0 | test | — |
| rebuild-34 | The documentation and review steps start only after a verification result of passed or passed-with-unverified. | implemented | 0.1.0 | test | — |
| rebuild-35 | ~~The review step passes when a review report from this run exists in the inbox.~~ | removed | 0.1.0 | test | D00126 |
| rebuild-36 | The documentation step generates the documentation and the root `README.md` according to the documentation layer and always writes `inbox/rebuild-assumptions-<date>.md`; its gate requires that file, the `README.md`, passing tests and unchanged hashes. | implemented | 0.1.0 | test | — |
| rebuild-37 | With old code set to reference-only, only the architect agent may read files under the source path; with none nobody may; nobody may ever write there. | implemented | unreleased | test | D00030 |
| rebuild-38 | When the rebuild finishes the command line creates a rebuild audit event with source path and version, layer choices, models, verification result and a link to the report, sets the status to done and removes `.lock-tests`. | implemented | 0.1.0 | test | — |
| rebuild-39 | The state, progress and verdict files of a finished rebuild stay as a record, and the clean command moves them to the archive. | implemented | 0.1.0 | test | — |
| rebuild-40 | The orchestrator's final summary states the verification result, points to the report and tells the user to run `/sdd-amber:resolve`. | implemented | unreleased | review | — |
| rebuild-41 | `.amber/progress.json` is written atomically by the command line at every state change of a run: start, next, advance, pause, resume and abort, and when the stop hook pauses a run. | implemented | 0.1.0 | test | D00040 |
| rebuild-42 | The phase list has the same fixed phase IDs and order in every project, and phases a run does not use are listed as skipped. | implemented | 0.1.0 | test | — |
| rebuild-43 | ~~The list of steps is complete from the start of a run, so the step total does not change, except that a repair attempt adds a step.~~ | removed | 0.1.0 | test | D00126 |
| rebuild-44 | Percentages are whole numbers from 0 to 100 computed from finished steps and from completed rules in scope. | implemented | 0.1.0 | test | — |
| rebuild-45 | Step durations are measured between starting and finishing a step in whole seconds and exclude time spent paused. | implemented | 0.1.0 | test | — |
| rebuild-46 | The estimate of remaining time is the number of remaining steps times the median duration of finished steps of the same phase, from this run or from earlier runs of the project, with a confidence of low, medium or high; without any basis the estimate is null. | implemented | 0.1.0 | test | — |
| rebuild-47 | A run is reported as stalled by the status command when it is running but its last update is older than the longest step duration plus 15 minutes. | implemented | 0.1.0 | test | — |
| rebuild-48 | For more than 2,000 rules the list of rules is omitted from the file and marked as omitted, while the counts remain. | implemented | 0.1.0 | test | — |
| rebuild-49 | The architecture, skeleton, tests, code and documentation steps receive the list of files the user added to `.amber/rebuild/import/`; a wish about technology or design there is binding for the architect, and for behavior the rules win over this material. | implemented | 0.1.0 | test | D00121 |
| rebuild-50 | A rule that was only planned in the source becomes implemented with `Since: unreleased` when its tests pass in the rebuild. | implemented | 0.1.0 | test | — |
| rebuild-51 | Started in a project that is not prepared for a rebuild, the skill changes nothing and names the steps in order: export in the old project, copy the export into the import folder, import here. | implemented | 0.1.0 | test | D00121 |
| rebuild-52 | When a pause after the architecture was asked for, the run becomes paused, says first that the software is not built yet and that starting the skill again builds it, and then shows a summary of the technology, module mapping, data migration plan and configured commands. | implemented | 0.1.0 | test | D00124 |
| rebuild-53 | When the rebuild finishes, the changelog of the source is placed in the project root, unless the project already has one. | implemented | 0.1.0 | test | D00124 |
| rebuild-54 | When the rebuild finishes, the open points its agents noted on the way are collected in the assumptions file and the single notes are archived; notes of the user and items that came with the import stay as they are. | implemented | 0.1.0 | test | D00124 |
| rebuild-55 | The test and code steps of an area that has no rule, fixed requirement, golden case, contract or attachment are skipped. | implemented | 0.1.0 | test | — |
| rebuild-56 | The step order is: setup, architecture variants, judging passes, architecture, optional pause, skeleton, per area tests red then code green, refactor, verification, optional review loop, documentation, done. | implemented | 0.1.0 | test | D00126 |
| rebuild-57 | After the verification a fresh reviewer checks the whole project and writes its findings to local state, never to the inbox; findings of severity high or medium that were never sent before go to a fix followed by another review, while review rounds are left (the same setting as for implement). A review that cannot be completed ends the loop and never blocks the rebuild. | implemented | 0.1.0 | test | D00126 |
| rebuild-58 | A finding of the review is sent to a fix at most once; what comes back or is found in the last round becomes one decision with status shortcut when the rebuild ends. | implemented | 0.1.0 | test | D00126 |
| rebuild-59 | A fix passes only when the lint check and all hard checks of the verification pass again, and the report is written anew. | implemented | 0.1.0 | test | D00126 |
| rebuild-60 | Planned rules verified by review that the rebuild's checklist does not contain, such as the technology rules of a new design, are checked by the reviewer and become implemented when the rebuild ends and no open finding names them. | implemented | 0.1.0 | test | D00126 |
| rebuild-61 | When a rebuild is done, the skill starts the release without asking, as after implement; a rebuild without any changed rule is released as a patch version. | implemented | 0.1.0 | test | D00126 |
| rebuild-62 | The list of steps is complete from the start of a run, so the step total does not change, except that a repair attempt and each further round of the review loop add steps. | implemented | 0.1.0 | test | D00126 |
| rebuild-63 | The architecture gate requires at least one non-removed technology rule, the settings above, and passing validation. | implemented | 0.2.0 | test | D00138 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| rebuild-F1 | The skill is named `rebuild`, is started as `/sdd-amber:rebuild`, can be started only by the user, and takes no argument. | implemented | unreleased | test | build-instructions-v2.md section 5.0 and 5.10 |
| rebuild-F2 | A rebuild is not finished while any check fails, regardless of what the model claims. | implemented | 0.1.0 | test | build-instructions-v2.md section 5.10.2 |
| rebuild-F3 | The phase IDs of `progress.json` are exactly: setup, arch-variants, arch-judge, architecture, pause, skeleton, red, green, promote, refactor, verify, review, docs, done. | implemented | 0.1.0 | test | build-instructions-v2.md section 8.6.1 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| rebuild-1, rebuild-2, rebuild-3, rebuild-4, rebuild-5, rebuild-6, rebuild-7, rebuild-8, rebuild-9, rebuild-10, rebuild-11, rebuild-12 | The conversation will be compacted, so the phase logic must live outside the model's memory and nothing may depend on the model's claims. | stated | D00027 |
| rebuild-13, rebuild-14, rebuild-15, rebuild-16, rebuild-17, rebuild-18, rebuild-19, rebuild-20 | Nothing may be forgotten and no test setup may be weakened; a rebuild is not finished while a check fails. | stated | D00003 |
| rebuild-21, rebuild-22, rebuild-23, rebuild-24, rebuild-25, rebuild-26, rebuild-27, rebuild-28, rebuild-29 | Tests must be proven able to fail, and tests must never be changed to make code pass. | stated | D00028 |
| rebuild-30, rebuild-31, rebuild-32, rebuild-33, rebuild-34, rebuild-35, rebuild-36 | A model's statement that the work is done proves nothing; hard checks and an independent verifier decide. | stated | D00029 |
| rebuild-37, rebuild-38, rebuild-39, rebuild-40 | The old code's flaws must not be inherited, and a finished rebuild must leave a record. | stated | D00030 |
| rebuild-41, rebuild-42, rebuild-43, rebuild-44, rebuild-45, rebuild-46, rebuild-47, rebuild-48 | Other systems and users need to see how far a run is and whether it stalled, in one structure for both kinds of run. | stated | D00040 |
| rebuild-F1, rebuild-F2, rebuild-F3 | Skill name and access are user mandates. | stated | D00027 |
| rebuild-49 | The user may add more information before the rebuild starts and expects it to be used. | stated | D00121 |
| rebuild-50 | A wish added shortly before the rebuild is built by it like every other rule and must not look unfinished afterwards. | derived | — |
| rebuild-51 | The earlier message left the user without a clear next step. | stated | D00121 |
| rebuild-52, rebuild-53 | The user took a paused run for a failed one, because a changelog was there but no software. | stated | D00124 |
| rebuild-54 | Many small files left in the inbox confused the user. | stated | D00124 |
| rebuild-55 | Working on an empty area costs time and produces files that nothing asks for. | derived | — |
| rebuild-56, rebuild-57, rebuild-58, rebuild-59, rebuild-61 | Findings are to be solved without the user, by a model that did not write the code, and one issue is not tried twice because it does not get better. | stated | D00126 |
| rebuild-60 | A finished rebuild must not look unfinished. | derived | D00126 |
| rebuild-62 | Users need a reliable total to judge how far a run is. | derived | D00126 |
| rebuild-63 | Only trusted code owners change the settings, so a second confirmation of a reviewed change adds work without protection. | stated | D00138 |

## Out of scope
Configuring a rebuild (see `rebuild-config`), designing architecture variants (see `architect`), and using the old code as a template.

## Open points
None.
