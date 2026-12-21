# E00032 – Fixed requirements of the integrations area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: integrations
- Rules: integrations-F1, integrations-F2, integrations-F3
- Decisions: —
- Comparison: —
- Relates to: E00016

## Summary
Adds the literal names, formats and wording that the integrations area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00032.R1 | The plugin is called `sdd-amber`, and its manifest is `.claude-plugin/plugin.json`. | — (not stated) | prompt | integrations-F1 |
| E00032.R2 | The plugin never performs git write operations, in skills, hooks and the command line alike. | — (not stated) | prompt | integrations-F2 |
| E00032.R3 | The runtime requirement is Python 3.9 or newer with the standard library only. | — (not stated) | prompt | integrations-F3 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| integrations-F1 | The plugin is called `sdd-amber`, and its manifest is `.claude-plugin/plugin.json`. |
| integrations-F2 | The plugin never performs git write operations, in skills, hooks and the command line alike. |
| integrations-F3 | The runtime requirement is Python 3.9 or newer with the standard library only. |

## Assumptions
None.
