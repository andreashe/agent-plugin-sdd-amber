# E00023 – Fixed requirements of the release area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: release
- Rules: release-F1, release-F2
- Decisions: —
- Comparison: —
- Relates to: E00007

## Summary
Adds the literal names, formats and wording that the release area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00023.R1 | The skill is named `release`, is started as `/sdd-amber:release`, can be started only by the user, and accepts the optional argument `[version]`. | — (not stated) | prompt | release-F1 |
| E00023.R2 | The file `CHANGELOG.md` lives outside `.amber/` and is never used as a source of the blueprint. | — (not stated) | prompt | release-F2 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| release-F1 | The skill is named `release`, is started as `/sdd-amber:release`, can be started only by the user, and accepts the optional argument `[version]`. |
| release-F2 | The file `CHANGELOG.md` lives outside `.amber/` and is never used as a source of the blueprint. |

## Assumptions
None.
