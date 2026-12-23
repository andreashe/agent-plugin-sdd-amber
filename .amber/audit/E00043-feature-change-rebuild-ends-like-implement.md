# E00043 – Rebuild ends like implement

- Kind: feature-change
- Date: 2026-12-23
- Source: prompt
- Areas: rebuild
- Rules: rebuild-56, rebuild-57, rebuild-58, rebuild-59, rebuild-60, rebuild-61, rebuild-62
- Decisions: D00126
- Comparison: —
- Relates to: E00041

## Summary
Brings the independent check with repairs and the versioning step to the end of a rebuild.

## Business reason
Both kinds of run should end alike and need no action by the user. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00043.R1 | Problems found by an independent check of rebuilt software are repaired automatically, each with a single attempt. | see business reason | prompt | rebuild-56, rebuild-57, rebuild-58, rebuild-59, rebuild-60, rebuild-62 |
| E00043.R2 | Rebuilt software receives its version and history entry unattended. | see business reason | prompt | rebuild-61 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| rebuild-56 | The step order is: setup, architecture variants, judging passes, architecture, optional pause, skeleton, per area tests red then code green, refactor, verification, optional review loop, documentation, done. |
| rebuild-57 | After the verification a fresh reviewer checks the whole project and writes its findings to local state, never to the inbox; findings of severity high or medium that were never sent before go to a fix followed by another review, while review rounds are left (the same setting as for implement). A review that cannot be completed ends the loop and never blocks the rebuild. |
| rebuild-58 | A finding of the review is sent to a fix at most once; what comes back or is found in the last round becomes one decision with status shortcut when the rebuild ends. |
| rebuild-59 | A fix passes only when the lint check and all hard checks of the verification pass again, and the report is written anew. |
| rebuild-60 | Planned rules verified by review that the rebuild's checklist does not contain, such as the technology rules of a new design, are checked by the reviewer and become implemented when the rebuild ends and no open finding names them. |
| rebuild-61 | When a rebuild is done, the skill starts the release without asking, as after implement; a rebuild without any changed rule is released as a patch version. |
| rebuild-62 | The list of steps is complete from the start of a run, so the step total does not change, except that a repair attempt and each further round of the review loop add steps. |

## Assumptions
None.
