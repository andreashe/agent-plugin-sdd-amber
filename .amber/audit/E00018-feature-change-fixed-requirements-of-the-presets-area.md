# E00018 – Fixed requirements of the presets area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: presets
- Rules: presets-F1, presets-F2
- Decisions: —
- Comparison: —
- Relates to: E00002

## Summary
Adds the literal names, formats and wording that the presets area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00018.R1 | The skill is named `presets`, is started as `/sdd-amber:presets`, can be started only by the user, and accepts the optional argument `[preset-name …]`. | — (not stated) | prompt | presets-F1 |
| E00018.R2 | The built-in presets are named `docs-split` (layer `docs`) and `linting` (layer `linting`). | — (not stated) | prompt | presets-F2 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| presets-F1 | The skill is named `presets`, is started as `/sdd-amber:presets`, can be started only by the user, and accepts the optional argument `[preset-name …]`. |
| presets-F2 | The built-in presets are named `docs-split` (layer `docs`) and `linting` (layer `linting`). |

## Assumptions
None.
