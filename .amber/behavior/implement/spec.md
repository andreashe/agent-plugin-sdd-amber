# Implement

<!-- amber:area id=implement -->

## Purpose
The skill `/sdd-amber:implement` is the explicit 'now build it' command. It builds `planned` rules from start to finish without asking the user anything, because every question was settled by `resolve`. It serves the user who has clarified wishes and wants them built.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| implement-1 | ~~A run starts only when validation passes, the project commands are trusted, no rebuild is in progress, no unanswered question concerns a rule in scope, and a test command is configured or can be chosen by the run (rule implement-21).~~ | removed | 0.1.0 | test | D00138 |
| implement-2 | A run starts only when every rule in scope belongs to a feature event whose readiness check passed; rules planned directly by a prompt are accepted. | implemented | 0.1.0 | test | — |
| implement-3 | Without arguments the scope is all planned rules of ready features; the arguments `--area`, `--feature` and a list of rule IDs narrow it. | implemented | 0.1.0 | test | — |
| implement-4 | The areas are ordered by dependency and the run state is written to `.amber/.state/implement-state.json`. | implemented | 0.1.0 | test | — |
| implement-5 | Starting without arguments resumes an existing paused run. | implemented | 0.1.0 | test | — |
| implement-6 | A failed precondition stops the start with a clear message and changes nothing. | implemented | 0.1.0 | test | — |
| implement-7 | For each area the tests are written first and the red gate requires that every rule in scope has a tagged test, that none of these tests passes and that no previously passing tagged test fails. | implemented | 0.1.0 | test | — |
| implement-8 | After the red gate the new test files are added to `.lock-tests`. | implemented | 0.1.0 | test | — |
| implement-9 | The green gate requires that all tagged tests of the rules in scope pass, that nothing regressed and that locked test files are unchanged. | implemented | 0.1.0 | test | — |
| implement-10 | The promote step sets only rules with green tests to implemented, using the same promotion as a manual change. | implemented | 0.1.0 | test | — |
| implement-11 | After all areas the documentation is updated according to the documentation layer, the gate requires tests still green, and the run's lock entries are removed before the run is set to done. | implemented | 0.1.0 | test | — |
| implement-12 | During a run the skill asks no question; when an agent meets a point the rules do not settle, it chooses the reading closest to the rule text, records it in `inbox/implement-assumption-<date>.md` and continues. | implemented | 0.1.0 | test | D00036 |
| implement-13 | After the configured number of failed attempts in an area, the area is marked blocked, its rules stay planned, an inbox item explains why, and the run continues with the next area. | implemented | 0.1.0 | test | — |
| implement-14 | The run can be paused, resumed and aborted from the command line; abort ends the run, removes this run's lock entries and leaves all rules as they are. | implemented | 0.1.0 | test | — |
| implement-15 | While a run is running, only the agent named by the next-step command may write files. | implemented | 0.2.0 | test | — |
| implement-16 | The run's progress is written to `.amber/progress.json` as described for runs in general. | implemented | 0.1.0 | test | — |
| implement-17 | The final summary lists the rules now implemented, blocked areas, the assumptions written and the features whose status changed. | implemented | 0.1.0 | test | — |
| implement-18 | If the session ends before the run is done, starting the skill without arguments resumes the run from its state file. | implemented | 0.1.0 | test | — |
| implement-19 | ~~Before every start or resume the skill tries to write the guard self-test file; when that file exists afterwards, the hooks are not active, so the run deletes it and does not start.~~ | removed | 0.1.0 | test | D00107 |
| implement-20 | A readiness point fails only when a line, or the value after a label on a line, starts with "not ready", "not passed" or "failed", or when a task-list box is unticked; the same words inside a sentence do not fail it. | implemented | 0.1.0 | test | D00106 |
| implement-21 | ~~When no test command is configured, the run chooses one itself from the project files, otherwise from the language named in the technology layer, stores it with test paths and records command trust for it without asking; the choice is named in the start summary.~~ | removed | 0.1.0 | test | D00138 |
| implement-22 | When a run ends, the assumptions the agents recorded become decision records with origin ai, linked to the rules they name, and the notes leave the inbox, so that they cause no questions. | implemented | 0.1.0 | test | D00113 |
| implement-23 | When a run ends done with no blocked area, the skill starts the release skill without arguments and reports its result in the summary. | implemented | 0.1.0 | test | D00114 |
| implement-24 | After the docs step a fresh reviewer checks the run and writes its findings to local state, never to the inbox; findings of severity high or medium that were never sent before go to a fix step followed by another review, while review rounds are left (default 2, configurable, 0 switches the loop off). | implemented | 0.1.0 | test | D00116 |
| implement-25 | A finding is sent to a fix at most once; findings that come back after their fix and new findings of the last round stay unresolved and become one decision with status shortcut when the run ends; the progress shows the review round, the maximum and the open, fixed and unresolved findings. | implemented | 0.1.0 | test | D00116 |
| implement-26 | ~~While the review loop is on, the planned rules verified by review (of areas of ready features and of all layers) are given to the reviewer to check; when the run ends, those that no open finding names are set to implemented, the others stay planned.~~ | removed | 0.1.0 | test | D00139 |
| implement-27 | When an installed preset has setup commands that never ran, the run gets a tools step before the docs step whose gate requires the project lint check to pass and the tests to stay green; on success the settings that waited for the setup are switched on; a tools step that keeps failing is skipped and does not block the run. | implemented | 0.1.0 | test | D00118 |
| implement-28 | ~~A run starts only when validation passes, no rebuild is in progress, no unanswered question concerns a rule in scope, and a test command is configured or can be chosen by the run (rule implement-21).~~ | removed | 0.2.0 | test | D00138, D00154 |
| implement-29 | When no test command is configured, the run chooses one itself from the project files, otherwise from the language named in the technology layer, stores it with test paths without asking; the choice is named in the start summary. | implemented | 0.2.0 | test | D00138 |
| implement-30 | The reviewer of the review loop gives a verdict (met, not-met or unsure) for every rule the run built or has to confirm by review, and for no other rule; met names at least one place (file and lines). The gate refuses a missing verdict, a place that does not exist and a not-met without a finding. | implemented | 0.2.0 | test | D00139 |
| implement-31 | A later review round asks again only for rules that were not met, that a fixed finding names, or whose named place changed. | implemented | 0.2.0 | test | D00139 |
| implement-32 | While the review loop is on, the planned rules verified by review (of areas of ready features and of all layers) are given to the reviewer; when the run ends, those with the verdict met and without an open finding are set to implemented, the others stay planned. | implemented | 0.2.0 | test | D00139 |
| implement-33 | The test strength check is off by default and is switched on with `implement.testStrength.enabled`; it changes the lines the reviewer named for a rule in a temporary copy of the project and expects a tagged test of that rule to fail; the project itself is never changed. | implemented | 0.2.0 | test | D00139 |
| implement-34 | A rule whose tests notice none of the tried changes goes once to the test writer, who adds a test, and is checked again; a rule that stays weak is recorded with the open findings of the run. | implemented | 0.2.0 | test | D00139 |
| implement-35 | The strength check ends after a configured time (5 minutes by default) and names the rules it did not reach; when the tests do not run in the copy or do not use its code, it reports that it could not be performed. It never blocks a run. | implemented | 0.2.0 | test | D00139 |
| implement-36 | Started without arguments and without an unfinished run, the skill runs `resolve` once before the build when something new waits for it, and then builds in the same run; there is no setting for this. | implemented | 0.3.0 | review | D00153 |
| implement-37 | New wishes (in the requests file, in the exchange file, or as notes from a person or another system) and answered questions wait for `resolve`; findings of extraction and review, unanswered questions and a wish that an unanswered question refers to do not. While a run is unfinished, nothing is resolved first. | implemented | 0.3.0 | test | D00153 |
| implement-38 | With an area, a feature or rule IDs as arguments, or with an unfinished run, the skill leaves the inbox alone and names the waiting wishes in its summary. | implemented | 0.3.0 | review | D00153 |
| implement-39 | The final summary names the choices `resolve` made and the questions it left; when `resolve` could not work, nothing is built and the reason is shown. | implemented | 0.3.0 | review | D00153 |
| implement-40 | A run starts only when validation passes, no rebuild is in progress and a test command is configured or can be chosen by the run (rule implement-29). Rules an unanswered question is about are left out and named; the start is refused when no other rule remains or when the rules or the feature were selected explicitly. | implemented | 0.3.0 | test | D00154 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| implement-F1 | The skill is named `implement`, is started as `/sdd-amber:implement`, can be started only by the user, and accepts the optional arguments `[--area <id>] [--feature <E-id>] [<rule-id> …]`. | implemented | 0.2.0 | test | build-instructions-v2.md section 5.0 and 5.12 |
| implement-F2 | An implement run builds without asking the user anything. | implemented | 0.2.0 | review | build-instructions-v2.md section 5.12 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| implement-1, implement-2, implement-3, implement-4, implement-5, implement-6 | Nothing may be built from an unclear or inconsistent state, and nothing may collide with other runs. | stated | D00036 |
| implement-7, implement-8, implement-9, implement-10, implement-11, implement-19 | The same discipline as in a rebuild protects behavior while building rules. | stated | D00003 |
| implement-12, implement-13, implement-14, implement-15, implement-16, implement-17, implement-18 | No dialogs during a build run, and the user must still learn what was assumed. | stated | D00036 |
| implement-F1, implement-F2 | Skill name, access, arguments and the no-questions rule are user mandates. | stated | D00036 |
| implement-20 | A sentence about error behavior must not stop a run; only a real gap may. | stated | D00106 |
| implement-21 | The user wants no interaction during implementation; a best choice is made and reported. | stated | D00107 |
| implement-22 | Questions after a finished implementation annoy; the choices stay traceable as decisions. | stated | D00113 |
| implement-23 | The user wants a stamped version and changelog without a further command. | stated | D00114 |
| implement-24, implement-25 | An independent check improves the result without asking the user, and a bounded loop cannot run forever. | stated | D00116 |
| implement-26, implement-27 | Rules that tests cannot prove and the chosen tools must also be finished by a run; work that is done must not look planned. | stated | D00118 |
| implement-28, implement-29 | Only trusted code owners change the settings, so a second confirmation of a reviewed change adds work without protection. | stated | D00138 |
| implement-30, implement-31, implement-32, implement-33, implement-34, implement-35 | The user wants to rely on it that every wish is built and proven, with as little checking of their own as possible and without long runs. | stated | D00139 |
| implement-36 | One command should lead from a wish to finished software; whoever wants to check the rules first runs resolve alone. | stated | D00153 |
| implement-37 | Only what the user asked for may start a build; leftovers must not trigger needless rounds. | derived | D00153 |
| implement-38 | A narrowed build must stay narrow, and rules must not change in the middle of a run. | derived | D00153 |
| implement-39 | A misread wish must be easy to notice. | derived | D00153 |
| implement-40 | One open point must not hold up independent work. | derived | D00154 |

## Out of scope
Clarifying wishes (see `resolve`), choosing architecture (see `architect`), and rebuilding whole projects (see `rebuild`).

## Open points
None.
