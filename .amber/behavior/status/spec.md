# Status

<!-- amber:area id=status -->

## Purpose
The skill `/sdd-amber:status` shows the state of the blueprint without model reasoning, and this area also defines how the status of rules, requirements and features is computed from the current specs. It serves the user asking 'where are we?' and other software asking the same.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| status-1 | The skill runs only the `status` command and shows its output unchanged, without further reading. | implemented | 0.1.0 | test | — |
| status-2 | The skill still works when the blueprint's format is outdated. | implemented | unreleased | test | — |
| status-3 | Without an area argument, only the summary table and the list of problems are printed; with `--area <name>` the details of that area are printed. | implemented | 0.1.0 | test | — |
| status-4 | The command can print the same information as JSON. | implemented | 0.1.0 | test | — |
| status-5 | The command never changes any blueprint file except the generated `status.json`. | implemented | 0.1.0 | test | — |
| status-6 | The command that only rewrites `status.json` changes no other file. | implemented | 0.1.0 | test | — |
| status-7 | For every area the status shows the number of rules per status and the number of rules that are verified by review only. | implemented | 0.1.0 | test | — |
| status-8 | The status lists the non-removed rules marked for tests that have no tagged test. | implemented | 0.1.0 | test | — |
| status-9 | The status lists tests that reference unknown rule IDs. | implemented | 0.1.0 | test | — |
| status-10 | ~~The status lists rules marked implemented or shortcut whose tests fail, but only when asked to run the tests and the test command is trusted; in precise mode per rule, in coarse mode as one overall result.~~ | removed | 0.1.0 | test | D00138 |
| status-11 | The status says which test result mode is active and recommends a test report when only the coarse mode is possible. | implemented | 0.1.0 | test | — |
| status-12 | The status lists superseded decisions that non-removed rules still reference. | implemented | 0.1.0 | test | — |
| status-13 | The status counts per area the rules without a rationale entry and the rules whose reason is not stated. | implemented | 0.1.0 | test | — |
| status-14 | The status warns about spec files longer than 300 lines. | implemented | 0.1.0 | test | — |
| status-15 | The status shows features by computed status (done, partial, planned, dropped) and lists the features that are not done. | implemented | 0.1.0 | test | — |
| status-16 | The status shows the number of architecture decisions, the rules without origin, the open inbox items and the unanswered questions. | implemented | 0.1.0 | test | — |
| status-17 | When area paths are configured, the status lists changed files that belong to no area. | implemented | 0.1.0 | test | — |
| status-18 | ~~The status shows validation errors, the format version, the command trust state, a rebuild or implement run in progress, and the number of implement assumptions.~~ | removed | 0.1.0 | test | D00138 |
| status-19 | ~~The project overview states one next action out of: none, answer-questions, run-resolve, run-implement, resume-run, fix-blocked, run-migrate, update-plugin, trust-commands, fix-validation.~~ | removed | 0.1.0 | test | D00121 |
| status-20 | The audit status command prints all features with their computed status, can restrict the output to features that are not done, and can print the live index as JSON. | implemented | 0.1.0 | test | — |
| status-21 | Showing an audit event prints the event together with its computed status. | implemented | unreleased | test | — |
| status-22 | The status of a feature is never stored; it is computed from the current status of the rules of its event and of every feature-change event that relates to it. | implemented | 0.1.0 | test | D00034 |
| status-23 | A feature is done when every non-removed rule is implemented or shortcut, partial when at least one but not all are, planned when none is, and dropped when every rule is removed or a feature-change event drops it. | implemented | 0.1.0 | test | — |
| status-24 | A done feature with at least one shortcut rule is reported as done with shortcuts. | implemented | 0.1.0 | test | — |
| status-25 | A rule that was replaced counts through its replacement, found through the decision that removed it. | implemented | unreleased | test | — |
| status-26 | A requirement's status is computed from its rules as done, partial, planned, dropped, or covered when all its rules existed before the request and are implemented. | implemented | unreleased | test | — |
| status-27 | Requirements that existing rules already cover count with those rules. | implemented | unreleased | test | — |
| status-28 | A feature reports as done even if some of its rules are verified by review only, and the index marks those rules separately. | implemented | unreleased | test | — |
| status-29 | Every skill without a run state writes `.amber/progress.json` with the skill as kind, its steps and the current step, from its start check to its end, unless an implement or rebuild run is open. | implemented | 0.1.0 | test | D00117 |
| status-30 | A skill started by another skill while that skill's progress is open does not replace that progress. | implemented | 0.1.0 | test | D00117 |
| status-31 | `inbox/status.json` is rewritten by every command that changes inbox files, and an area list in a note header may be written with or without square brackets. | implemented | 0.1.0 | test | — |
| status-32 | ~~The project overview states one next action out of: none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, trust-commands, fix-validation.~~ | removed | 0.1.0 | test | D00138 |
| status-33 | The status lists rules marked implemented or shortcut whose tests fail, but only when asked to run the tests; in precise mode per rule, in coarse mode as one overall result. | implemented | 0.2.0 | test | D00138 |
| status-34 | The status shows validation errors, the format version, a rebuild or implement run in progress, and the number of implement assumptions. | implemented | 0.2.0 | test | D00138 |
| status-35 | The project overview states one next action out of: none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, fix-validation. | implemented | 0.2.0 | test | D00138 |
| status-36 | The status shows how many requirements of the features in the next release are proven and names the open ones. | implemented | 0.2.0 | test | D00139 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| status-F1 | The skill is named `status`, is started as `/sdd-amber:status`, may also be started by the model, and accepts the optional argument `[--area <name>]`. | implemented | unreleased | test | build-instructions-v2.md section 5.0 and 5.5 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| status-1, status-2, status-3, status-4, status-5, status-6 | Status must be fast, cheap and trustworthy, so the skill shows script output unchanged. | stated | D00014 |
| status-7, status-8, status-9, status-10, status-11, status-12, status-13, status-14 | The user needs to see per area whether the rules are built, tested and justified. | stated | D00017 |
| status-15, status-16, status-17, status-18, status-19, status-20, status-21 | Project-level questions ('what did I ask for, is it done, does the user have to act?') must be answerable at any time. | stated | D00034 |
| status-22, status-23, status-24, status-25, status-26, status-27, status-28 | Stored statuses go stale, so the state of a feature must always be derived from the current specs. | stated | D00034 |
| status-F1 | Skill name, access and arguments are user mandates. | stated | D00014 |
| status-29, status-30 | Other applications must see what is going on in every phase from one file. | stated | D00117 |
| status-31 | Other applications read inbox/status.json; it must not list notes that are gone. | derived | — |
| status-32 | A caller must be able to tell a prepared rebuild from an interrupted one. | derived | D00121 |
| status-33, status-34, status-35 | Only trusted code owners change the settings, so a second confirmation of a reviewed change adds work without protection. | stated | D00138 |
| status-36 | The user wants to rely on it that every wish is built and proven, with as little checking of their own as possible and without long runs. | stated | D00139 |

## Out of scope
Changing any rule, decision or event; interpreting results with a model.

## Open points
The order of precedence among the possible next actions is not fixed by the specification when several apply at once; it is settled when the command is built and recorded as a decision.
