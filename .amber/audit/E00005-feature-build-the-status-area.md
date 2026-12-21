# E00005 – Build the status area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: status
- Rules: status-1, status-2, status-3, status-4, status-5, status-6, status-7, status-8, status-9, status-10, status-11, status-12, status-13, status-14, status-15, status-16, status-17, status-18, status-19, status-20, status-21, status-22, status-23, status-24, status-25, status-26, status-27, status-28
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the status area of the plugin: the skill `/sdd-amber:status` shows the state of the blueprint without model reasoning, and this area also defines how the status of rules, requirements and features is computed from the current specs.

## Business reason
Status must be fast, cheap and trustworthy, so the skill shows script output unchanged. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00005.R1 | The skill runs only the `status` command and shows its output unchanged, without further reading. | see business reason | prompt | status-1 |
| E00005.R2 | The skill still works when the blueprint's format is outdated. | see business reason | prompt | status-2 |
| E00005.R3 | Without an area argument, only the summary table and the list of problems are printed; with `--area <name>` the details of that area are printed. | see business reason | prompt | status-3 |
| E00005.R4 | The command can print the same information as JSON. | see business reason | prompt | status-4 |
| E00005.R5 | The command never changes any blueprint file except the generated `status.json`. | see business reason | prompt | status-5 |
| E00005.R6 | The command that only rewrites `status.json` changes no other file. | see business reason | prompt | status-6 |
| E00005.R7 | For every area the status shows the number of rules per status and the number of rules that are verified by review only. | see business reason | prompt | status-7 |
| E00005.R8 | The status lists the non-removed rules marked for tests that have no tagged test. | see business reason | prompt | status-8 |
| E00005.R9 | The status lists tests that reference unknown rule IDs. | see business reason | prompt | status-9 |
| E00005.R10 | The status lists rules marked implemented or shortcut whose tests fail, but only when asked to run the tests and the test command is trusted; in precise mode per rule, in coarse mode as one overall result. | see business reason | prompt | status-10 |
| E00005.R11 | The status says which test result mode is active and recommends a test report when only the coarse mode is possible. | see business reason | prompt | status-11 |
| E00005.R12 | The status lists superseded decisions that non-removed rules still reference. | see business reason | prompt | status-12 |
| E00005.R13 | The status counts per area the rules without a rationale entry and the rules whose reason is not stated. | see business reason | prompt | status-13 |
| E00005.R14 | The status warns about spec files longer than 300 lines. | see business reason | prompt | status-14 |
| E00005.R15 | The status shows features by computed status (done, partial, planned, dropped) and lists the features that are not done. | see business reason | prompt | status-15 |
| E00005.R16 | The status shows the number of architecture decisions, the rules without origin, the open inbox items and the unanswered questions. | see business reason | prompt | status-16 |
| E00005.R17 | When area paths are configured, the status lists changed files that belong to no area. | see business reason | prompt | status-17 |
| E00005.R18 | The status shows validation errors, the format version, the command trust state, a rebuild or implement run in progress, and the number of implement assumptions. | see business reason | prompt | status-18 |
| E00005.R19 | The project overview states one next action out of: none, answer-questions, run-resolve, run-implement, resume-run, fix-blocked, run-migrate, update-plugin, trust-commands, fix-validation. | see business reason | prompt | status-19 |
| E00005.R20 | The audit status command prints all features with their computed status, can restrict the output to features that are not done, and can print the live index as JSON. | see business reason | prompt | status-20 |
| E00005.R21 | Showing an audit event prints the event together with its computed status. | see business reason | prompt | status-21 |
| E00005.R22 | The status of a feature is never stored; it is computed from the current status of the rules of its event and of every feature-change event that relates to it. | see business reason | prompt | status-22 |
| E00005.R23 | A feature is done when every non-removed rule is implemented or shortcut, partial when at least one but not all are, planned when none is, and dropped when every rule is removed or a feature-change event drops it. | see business reason | prompt | status-23 |
| E00005.R24 | A done feature with at least one shortcut rule is reported as done with shortcuts. | see business reason | prompt | status-24 |
| E00005.R25 | A rule that was replaced counts through its replacement, found through the decision that removed it. | see business reason | prompt | status-25 |
| E00005.R26 | A requirement's status is computed from its rules as done, partial, planned, dropped, or covered when all its rules existed before the request and are implemented. | see business reason | prompt | status-26 |
| E00005.R27 | Requirements that existing rules already cover count with those rules. | see business reason | prompt | status-27 |
| E00005.R28 | A feature reports as done even if some of its rules are verified by review only, and the index marks those rules separately. | see business reason | prompt | status-28 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| status-1 | The skill runs only the `status` command and shows its output unchanged, without further reading. |
| status-2 | The skill still works when the blueprint's format is outdated. |
| status-3 | Without an area argument, only the summary table and the list of problems are printed; with `--area <name>` the details of that area are printed. |
| status-4 | The command can print the same information as JSON. |
| status-5 | The command never changes any blueprint file except the generated `status.json`. |
| status-6 | The command that only rewrites `status.json` changes no other file. |
| status-7 | For every area the status shows the number of rules per status and the number of rules that are verified by review only. |
| status-8 | The status lists the non-removed rules marked for tests that have no tagged test. |
| status-9 | The status lists tests that reference unknown rule IDs. |
| status-10 | The status lists rules marked implemented or shortcut whose tests fail, but only when asked to run the tests and the test command is trusted; in precise mode per rule, in coarse mode as one overall result. |
| status-11 | The status says which test result mode is active and recommends a test report when only the coarse mode is possible. |
| status-12 | The status lists superseded decisions that non-removed rules still reference. |
| status-13 | The status counts per area the rules without a rationale entry and the rules whose reason is not stated. |
| status-14 | The status warns about spec files longer than 300 lines. |
| status-15 | The status shows features by computed status (done, partial, planned, dropped) and lists the features that are not done. |
| status-16 | The status shows the number of architecture decisions, the rules without origin, the open inbox items and the unanswered questions. |
| status-17 | When area paths are configured, the status lists changed files that belong to no area. |
| status-18 | The status shows validation errors, the format version, the command trust state, a rebuild or implement run in progress, and the number of implement assumptions. |
| status-19 | The project overview states one next action out of: none, answer-questions, run-resolve, run-implement, resume-run, fix-blocked, run-migrate, update-plugin, trust-commands, fix-validation. |
| status-20 | The audit status command prints all features with their computed status, can restrict the output to features that are not done, and can print the live index as JSON. |
| status-21 | Showing an audit event prints the event together with its computed status. |
| status-22 | The status of a feature is never stored; it is computed from the current status of the rules of its event and of every feature-change event that relates to it. |
| status-23 | A feature is done when every non-removed rule is implemented or shortcut, partial when at least one but not all are, planned when none is, and dropped when every rule is removed or a feature-change event drops it. |
| status-24 | A done feature with at least one shortcut rule is reported as done with shortcuts. |
| status-25 | A rule that was replaced counts through its replacement, found through the decision that removed it. |
| status-26 | A requirement's status is computed from its rules as done, partial, planned, dropped, or covered when all its rules existed before the request and are implemented. |
| status-27 | Requirements that existing rules already cover count with those rules. |
| status-28 | A feature reports as done even if some of its rules are verified by review only, and the index marks those rules separately. |

## Assumptions
None.
