# E00046 – Extraction without questions, the resolver decides

- Kind: feature-change
- Date: 2026-12-23
- Source: prompt
- Areas: resolve
- Rules: resolve-51, resolve-52, resolve-53, resolve-54, resolve-55, resolve-56
- Decisions: D00129, D00130
- Comparison: —
- Relates to: E00034

## Summary
The resolver settles extracted findings and other open points on its own and leaves corrections to later notes.

## Business reason
The user trusts the judgement of the model and corrects single results afterwards. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00046.R1 | Processing the findings of an extraction produces zero questions, whatever the class of a finding. | Asking about software that already exists has no value; a spec may stay imperfect. | prompt | resolve-51, resolve-52 |
| E00046.R2 | Where a settled finding differs from the existing program, the rule waits as planned work for the build step. | see business reason | prompt | resolve-53 |
| E00046.R3 | Open points in other inbox content are decided by the resolver, except facts only a person can supply. | The model's judgement is trusted. | prompt | resolve-54 |
| E00046.R4 | Hard structural choices are settled by the scored architecture comparison. | see business reason | prompt | resolve-55 |
| E00046.R5 | Automatic choices are visible afterwards and can be corrected with a new note. | Corrections are cheap once the result is visible. | prompt | resolve-56 |

## Readiness
Path A, checked by Claude. Default taken: a question remains possible for a literal text or fact without a usable stand-in, and the two opt-in project settings keep working.

## Derived rules
| Rule | Text when recorded |
|---|---|
| resolve-51 | Findings from an extraction never lead to a question, also not when they are unclear, suspicious, contradictory or incomplete; the resolver settles every finding itself. |
| resolve-52 | A finding is settled in this order: the user's own instruction from the session history decides, the later one when two differ; otherwise what the software does today is kept; only an evident defect is replaced by the conventional correct behavior, and a detail without meaning for the user is left out of the rules. |
| resolve-53 | A rule settled from a finding that differs from what the software does today is written as planned and belongs to a feature event, so that `implement` corrects the software. |
| resolve-54 | The resolver also decides every open point of other inbox content; a newer wish of the user replaces older rules and decisions, a finding without a user behind it never does, and stored data and contracts get a compatible solution or one with a migration. A question is written only for a fact or a literal text that nobody but the user can know and that has no usable stand-in, or when a project setting asks for a confirmation or a reason. |
| resolve-55 | A choice between solutions with structural consequences that the resolver cannot rank itself goes to the architecture comparison and not to the user, also when no architecture trigger applies. |
| resolve-56 | The choices made while settling an extraction are recorded in a decision of origin AI, and the summary names the ones that change the software and says that a note in `requests.md` changes any of them. |

## Assumptions
None.
