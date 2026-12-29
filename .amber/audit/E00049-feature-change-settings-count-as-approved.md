# E00049 – Settings count as approved

- Kind: feature-change
- Date: 2026-12-29
- Source: prompt
- Areas: api, notify, hooks, implement, init, presets, rebuild, status, docs
- Rules: api-74, api-75, api-76, api-77, api-F11, api-F12, notify-14, hooks-72, hooks-73, implement-28, implement-29, init-28, presets-29, rebuild-63, status-33, status-34, status-35, docs-21, docs-22
- Decisions: D00138
- Comparison: —
- Relates to: E00047, E00015

## Summary
The separate approval of project commands and notification targets is dropped; a value in the settings file is sufficient.

## Business reason
Changes to the settings are made and reviewed by code owners only, so another approval brings no benefit. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00049.R1 | Commands configured for a project are executed without an earlier approval step. | see business reason | prompt | api-74, api-F11, hooks-72, implement-28, implement-29, init-28, presets-29, rebuild-63, status-33 |
| E00049.R2 | Switched-on receivers get their documents without an earlier approval step. | see business reason | prompt | notify-14 |
| E00049.R3 | The approval command and every hint that points to it disappear from the product. | see business reason | prompt | api-F12, api-75, api-76, api-77, hooks-73, status-34, status-35 |
| E00049.R4 | The user documentation names the owners of the settings file as the safeguard. | see business reason | prompt | docs-21, docs-22 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| api-74 | The five project commands (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) are used as soon as they are set in `amber.json`; there is no confirmation step and no command for one. |
| api-75 | The `preflight` command reports whether a Python interpreter and a blueprint were found, the blueprint root, the format check (ok, needs-migrate, too-new), whether the reference block with the rulebook import is present, the number of open inbox items and answered and unanswered questions, whether a rebuild is in progress and its step, and the models configured. |
| api-76 | The next action of the project status is one of none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin or fix-validation. |
| api-77 | JSON fields that reported the former confirmation stay in their documents within the schema version and always report the confirmed state; a former answer about it is accepted and ignored. |
| api-F11 | Project commands are argument lists and run without a confirmation. |
| api-F12 | The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `notify send\|status\|session`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|export\|import\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`. |
| notify-14 | Switched-on targets receive deliveries without any further confirmation; switching a target on in the settings is the consent. |
| hooks-72 | Linting runs only when lint on edit is on and the file lies inside the project root, outside `.amber/`, and matches a lint rule; the first matching rule is used. |
| hooks-73 | The session line contains only the parts that apply: an automatic migration that was just done with its backup path, open inbox items with unanswered questions, planned rules, a blueprint format that could not be migrated, and a rebuild or implement run in progress or paused with its progress. |
| implement-28 | A run starts only when validation passes, no rebuild is in progress, no unanswered question concerns a rule in scope, and a test command is configured or can be chosen by the run (rule implement-21). |
| implement-29 | When no test command is configured, the run chooses one itself from the project files, otherwise from the language named in the technology layer, stores it with test paths without asking; the choice is named in the start summary. |
| init-28 | When project files show a test command, the skill stores it with the test paths in `amber.json` without asking, and names both in the summary. |
| presets-29 | Installing `linting` stores lint rules and a project-wide lint command in `amber.json`; lint on edit is switched on at once only when the setup ran, otherwise it waits with the setup until the setup ran. |
| rebuild-63 | The architecture gate requires at least one non-removed technology rule, the settings above, and passing validation. |
| status-33 | The status lists rules marked implemented or shortcut whose tests fail, but only when asked to run the tests; in precise mode per rule, in coarse mode as one overall result. |
| status-34 | The status shows validation errors, the format version, a rebuild or implement run in progress, and the number of implement assumptions. |
| status-35 | The project overview states one next action out of: none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, fix-validation. |
| docs-21 | The troubleshooting page explains the Git Bash requirement on Windows, missing Python, a blocked rebuild and the hook switches. |
| docs-22 | The configuration page explains the permanent permission rule `Bash(sdd-amber *)`, who may change the project commands, test reports, model overrides and the retention setting for session history. |

## Assumptions
None.
