# E00025 – Fixed requirements of the rebuild-config area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: rebuild-config
- Rules: rebuild-config-F1, rebuild-config-F2
- Decisions: —
- Comparison: —
- Relates to: E00009

## Summary
Adds the literal names, formats and wording that the rebuild-config area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00025.R1 | The skill is named `rebuild-config`, is started as `/sdd-amber:rebuild-config`, can be started only by the user, and takes no argument. | — (not stated) | prompt | rebuild-config-F1 |
| E00025.R2 | A rebuild runs in its own session inside a new target directory, never in the source project. | — (not stated) | prompt | rebuild-config-F2 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| rebuild-config-F1 | The skill is named `rebuild-config`, is started as `/sdd-amber:rebuild-config`, can be started only by the user, and takes no argument. |
| rebuild-config-F2 | A rebuild runs in its own session inside a new target directory, never in the source project. |

## Assumptions
None.
