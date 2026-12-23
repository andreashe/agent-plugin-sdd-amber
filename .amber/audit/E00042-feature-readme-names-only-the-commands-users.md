# E00042 – README names only the commands users enter

- Kind: feature
- Date: 2026-12-23
- Source: prompt
- Areas: docs
- Rules: docs-16
- Decisions: D00125
- Comparison: —
- Relates to: —

## Summary
Shortens the command list of the entry page and explains the remaining ones elsewhere.

## Business reason
Commands that start on their own confuse people who read the entry page. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00042.R1 | The entry page of the plugin presents just the commands people enter themselves; background on the remaining ones is found in the deeper pages. | see business reason | prompt | docs-16 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| docs-16 | The root `README.md` is short: what the plugin is and which problem it solves, requirements, installation, a short quick start for a new project, an existing project and a rebuild, the skills a user has to type with one line each, one sentence on the skills that run by themselves, and links into the three indexes. |

## Assumptions
None.
