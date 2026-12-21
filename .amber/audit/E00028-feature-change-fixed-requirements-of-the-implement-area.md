# E00028 – Fixed requirements of the implement area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: implement
- Rules: implement-F1, implement-F2
- Decisions: —
- Comparison: —
- Relates to: E00012

## Summary
Adds the literal names, formats and wording that the implement area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00028.R1 | The skill is named `implement`, is started as `/sdd-amber:implement`, can be started only by the user, and accepts the optional arguments `[--area <id>] [--feature <E-id>] [<rule-id> …]`. | — (not stated) | prompt | implement-F1 |
| E00028.R2 | An implement run builds without asking the user anything. | — (not stated) | prompt | implement-F2 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| implement-F1 | The skill is named `implement`, is started as `/sdd-amber:implement`, can be started only by the user, and accepts the optional arguments `[--area <id>] [--feature <E-id>] [<rule-id> …]`. |
| implement-F2 | An implement run builds without asking the user anything. |

## Assumptions
None.
