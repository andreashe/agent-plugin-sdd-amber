# E00030 – Fixed requirements of the data area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: data
- Rules: data-F1, data-F2, data-F3, data-F4, data-F5, data-F6, data-F7, data-F8
- Decisions: —
- Comparison: —
- Relates to: E00014

## Summary
Adds the literal names, formats and wording that the data area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00030.R1 | The blueprint folder is named `.amber` and the program and plugin are named `sdd-amber`. | — (not stated) | prompt | data-F1 |
| E00030.R2 | `requests.md` has exactly the content: the heading `# Requests`, a blank line and the comment `<!-- Write new features, changes or corrections below this line, in your own words.`, ` Several wishes are fine. Then run /sdd-amber:resolve.`, ` This file is emptied again once its content has been taken over. -->`. | — (not stated) | prompt | data-F2 |
| E00030.R3 | Question IDs are `Q<n>`, unique for the whole lifetime of the blueprint. | — (not stated) | prompt | data-F3 |
| E00030.R4 | Decision IDs have five digits (`D00001`), audit events `E00001` with requirements `E00001.R1`, and comparisons `A00001`; beyond 99999 the number simply gets longer. | — (not stated) | prompt | data-F4 |
| E00030.R5 | The audit trail records feature requests as summary and requirements, never verbatim. | — (not stated) | prompt | data-F5 |
| E00030.R6 | Every spec has a Rationale section whose entries have the basis `stated`, `derived` or `not stated`. | — (not stated) | prompt | data-F6 |
| E00030.R7 | Behavior is always carried over in a rebuild and layers are chosen per rebuild, keep or free; a layer set to free is not deleted. | — (not stated) | prompt | data-F7 |
| E00030.R8 | Decision records are never deleted or rewritten, only superseded. | — (not stated) | prompt | data-F8 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| data-F1 | The blueprint folder is named `.amber` and the program and plugin are named `sdd-amber`. |
| data-F2 | `requests.md` has exactly the content: the heading `# Requests`, a blank line and the comment `<!-- Write new features, changes or corrections below this line, in your own words.`, ` Several wishes are fine. Then run /sdd-amber:resolve.`, ` This file is emptied again once its content has been taken over. -->`. |
| data-F3 | Question IDs are `Q<n>`, unique for the whole lifetime of the blueprint. |
| data-F4 | Decision IDs have five digits (`D00001`), audit events `E00001` with requirements `E00001.R1`, and comparisons `A00001`; beyond 99999 the number simply gets longer. |
| data-F5 | The audit trail records feature requests as summary and requirements, never verbatim. |
| data-F6 | Every spec has a Rationale section whose entries have the basis `stated`, `derived` or `not stated`. |
| data-F7 | Behavior is always carried over in a rebuild and layers are chosen per rebuild, keep or free; a layer set to free is not deleted. |
| data-F8 | Decision records are never deleted or rewritten, only superseded. |

## Assumptions
None.
