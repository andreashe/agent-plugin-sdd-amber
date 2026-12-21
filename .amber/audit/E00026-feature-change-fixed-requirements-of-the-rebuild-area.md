# E00026 – Fixed requirements of the rebuild area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: rebuild
- Rules: rebuild-F1, rebuild-F2, rebuild-F3
- Decisions: —
- Comparison: —
- Relates to: E00010

## Summary
Adds the literal names, formats and wording that the rebuild area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00026.R1 | The skill is named `rebuild`, is started as `/sdd-amber:rebuild`, can be started only by the user, and takes no argument. | — (not stated) | prompt | rebuild-F1 |
| E00026.R2 | A rebuild is not finished while any check fails, regardless of what the model claims. | — (not stated) | prompt | rebuild-F2 |
| E00026.R3 | The phase IDs of `progress.json` are exactly: setup, arch-variants, arch-judge, architecture, pause, skeleton, red, green, promote, refactor, verify, review, docs, done. | — (not stated) | prompt | rebuild-F3 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| rebuild-F1 | The skill is named `rebuild`, is started as `/sdd-amber:rebuild`, can be started only by the user, and takes no argument. |
| rebuild-F2 | A rebuild is not finished while any check fails, regardless of what the model claims. |
| rebuild-F3 | The phase IDs of `progress.json` are exactly: setup, arch-variants, arch-judge, architecture, pause, skeleton, red, green, promote, refactor, verify, review, docs, done. |

## Assumptions
None.
