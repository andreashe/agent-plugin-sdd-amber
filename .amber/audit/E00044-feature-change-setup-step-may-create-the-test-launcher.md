# E00044 – Setup step may create the test launcher

- Kind: feature-change
- Date: 2026-12-23
- Source: prompt
- Areas: hooks
- Rules: hooks-70
- Decisions: D00127
- Comparison: —
- Relates to: E00013

## Summary
Removes a contradiction that stopped every rebuild with its own test launcher.

## Business reason
A rebuild could not continue past the setup of the empty project. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00044.R1 | During a rebuild the agent that sets up the empty project can create the test launcher, although that file is closed to changes later. | see business reason | prompt | hooks-70 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| hooks-70 | The implementer may write the project and `.amber/inbox/`, but not the test paths, locked files or the rest of `.amber/`; it may write the protected paths only while a rebuild is running whose skeleton step is not finished. |

## Assumptions
None.
