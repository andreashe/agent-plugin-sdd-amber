# E00041 – Rebuild runs through to finished software

- Kind: feature-change
- Date: 2026-12-23
- Source: prompt
- Areas: rebuild-config, rebuild
- Rules: rebuild-config-43, rebuild-config-44, rebuild-52, rebuild-53, rebuild-54, rebuild-55
- Decisions: D00124
- Comparison: —
- Relates to: E00038

## Summary
Removes the automatic stop after the design phase and tidies what a rebuild leaves behind.

## Business reason
A stopped run was taken for a broken one, because no software had been created. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00041.R1 | Starting a prepared rebuild leads to working software in one go, whatever technology was chosen. | see business reason | prompt | rebuild-config-43, rebuild-55 |
| E00041.R2 | A run that stops on request before any code exists states this openly and names the way to go on. | see business reason | prompt | rebuild-52 |
| E00041.R3 | The product history shows up in the new project together with the software, not earlier. | see business reason | prompt | rebuild-config-44, rebuild-53 |
| E00041.R4 | After a rebuild the inbox holds a few recognisable documents instead of many single remarks. | see business reason | prompt | rebuild-54 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| rebuild-config-43 | Everything the user was not asked gets a default that is shown in the summary and can be changed in `.amber/rebuild.md` before the start: models from the project settings, old code not used, shortcuts kept, build order from the proposal, a review at the end, and no pause after the architecture, also when the technology changes. |
| rebuild-config-44 | The import leaves the changelog of the source in the import folder and does not place it in the project root. |
| rebuild-52 | When a pause after the architecture was asked for, the run becomes paused, says first that the software is not built yet and that starting the skill again builds it, and then shows a summary of the technology, module mapping, data migration plan and configured commands. |
| rebuild-53 | When the rebuild finishes, the changelog of the source is placed in the project root, unless the project already has one. |
| rebuild-54 | When the rebuild finishes, the open points its agents noted on the way are collected in the assumptions file and the single notes are archived; notes of the user and items that came with the import stay as they are. |
| rebuild-55 | The test and code steps of an area that has no rule, fixed requirement, golden case, contract or attachment are skipped. |

## Assumptions
None.
