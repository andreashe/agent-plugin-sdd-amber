# E00036 – Progress for every phase and an implement review loop

- Kind: feature-change
- Date: 2026-12-22
- Source: prompt
- Areas: implement, hooks, status
- Rules: implement-24, implement-25, hooks-67, status-29, status-30
- Decisions: D00116, D00117
- Comparison: —
- Relates to: E00035

## Summary
progress.json covers every skill; implement ends with an independent, bounded review-and-fix loop whose open findings are recorded as a shortcut decision.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00036.R1 | After the documentation step an independent reviewer checks the run; its findings feed a bounded number of fix rounds and never reach the inbox. | — (not stated) | prompt | implement-24 |
| E00036.R2 | A finding is fixed at most once; open findings end up as one recorded shortcut decision, and the progress shows round and counts. | — (not stated) | prompt | implement-25 |
| E00036.R3 | Only the reviewer can write the review findings files. | — (not stated) | prompt | hooks-67 |
| E00036.R4 | Every skill reports its steps in the progress file from start to end. | — (not stated) | prompt | status-29 |
| E00036.R5 | A skill started by another skill keeps the outer skill's progress. | — (not stated) | prompt | status-30 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| implement-24 | After the docs step a fresh reviewer checks the run and writes its findings to local state, never to the inbox; findings of severity high or medium that were never sent before go to a fix step followed by another review, while review rounds are left (default 2, configurable, 0 switches the loop off). |
| implement-25 | A finding is sent to a fix at most once; findings that come back after their fix and new findings of the last round stay unresolved and become one decision with status shortcut when the run ends; the progress shows the review round, the maximum and the open, fixed and unresolved findings. |
| hooks-67 | Only the reviewer may write the review findings files under `.amber/.state/review/`. |
| status-29 | Every skill without a run state writes `.amber/progress.json` with the skill as kind, its steps and the current step, from its start check to its end, unless an implement or rebuild run is open. |
| status-30 | A skill started by another skill while that skill's progress is open does not replace that progress. |

## Assumptions
None.
