# E00020 – Fixed requirements of the resolve area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: resolve
- Rules: resolve-F1, resolve-F2, resolve-F3
- Decisions: —
- Comparison: —
- Relates to: E00004

## Summary
Adds the literal names, formats and wording that the resolve area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00020.R1 | The skill is named `resolve`, is started as `/sdd-amber:resolve`, may also be started by the model, and takes no argument hint. | — (not stated) | prompt | resolve-F1 |
| E00020.R2 | Clarifying a feature happens only in `resolve`; `implement` never asks a question. | — (not stated) | prompt | resolve-F2 |
| E00020.R3 | Features that need no question are applied without confirmation (least human interaction), unless the project turned confirmation on. | — (not stated) | prompt | resolve-F3 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| resolve-F1 | The skill is named `resolve`, is started as `/sdd-amber:resolve`, may also be started by the model, and takes no argument hint. |
| resolve-F2 | Clarifying a feature happens only in `resolve`; `implement` never asks a question. |
| resolve-F3 | Features that need no question are applied without confirmation (least human interaction), unless the project turned confirmation on. |

## Assumptions
None.
