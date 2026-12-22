# E00040 – Next action for a prepared rebuild

- Kind: feature-change
- Date: 2026-12-22
- Source: prompt
- Areas: api, status
- Rules: api-69, status-32
- Decisions: D00121
- Comparison: —
- Relates to: E00038

## Summary
Adds one value to the list of next actions for a rebuild that is ready to start.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00040.R1 | The project overview distinguishes a prepared rebuild from one that was interrupted. | — (not stated) | prompt | api-69, status-32 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| api-69 | The next action of the project status is one of none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, trust-commands or fix-validation. |
| status-32 | The project overview states one next action out of: none, answer-questions, run-resolve, run-implement, resume-run, run-rebuild, fix-blocked, run-migrate, update-plugin, trust-commands, fix-validation. |

## Assumptions
None.
