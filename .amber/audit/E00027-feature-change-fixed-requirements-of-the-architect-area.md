# E00027 – Fixed requirements of the architect area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: architect
- Rules: architect-F1, architect-F2, architect-F3
- Decisions: —
- Comparison: —
- Relates to: E00011

## Summary
Adds the literal names, formats and wording that the architect area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00027.R1 | The skill is named `architect`, is started as `/sdd-amber:architect`, may also be started by the model, and accepts the optional argument `[topic]`. | — (not stated) | prompt | architect-F1 |
| E00027.R2 | Coverage of requirements is a knock-out criterion, and a variant that fails it is excluded before judging. | — (not stated) | prompt | architect-F2 |
| E00027.R3 | The judge scores in two passes with swapped order, and the strong model judges only when the passes disagree. | — (not stated) | prompt | architect-F3 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| architect-F1 | The skill is named `architect`, is started as `/sdd-amber:architect`, may also be started by the model, and accepts the optional argument `[topic]`. |
| architect-F2 | Coverage of requirements is a knock-out criterion, and a variant that fails it is excluded before judging. |
| architect-F3 | The judge scores in two passes with swapped order, and the strong model judges only when the passes disagree. |

## Assumptions
None.
