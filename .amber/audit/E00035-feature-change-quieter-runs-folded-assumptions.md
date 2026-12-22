# E00035 – Quieter runs, folded assumptions, automatic release

- Kind: feature-change
- Date: 2026-12-22
- Source: prompt
- Areas: hooks, implement, release, api
- Rules: hooks-66, implement-22, implement-23, release-17, api-64, api-65
- Decisions: D00112, D00113, D00114, D00115
- Comparison: —
- Relates to: E00034

## Summary
Fewer false alarms and questions after resolve and implement, an error log, and an automatic release at the end of implement.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00035.R1 | The stop check reminds about planned rules only after source code was edited. | — (not stated) | prompt | hooks-66 |
| E00035.R2 | Assumptions of the implementing agents become decision records and leave the inbox when a run ends. | — (not stated) | prompt | implement-22 |
| E00035.R3 | A finished implement run starts the release by itself. | — (not stated) | prompt | implement-23, release-17 |
| E00035.R4 | Failed commands are logged to a file and inbox status can exit zero. | — (not stated) | prompt | api-64, api-65 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| hooks-66 | The stop check collects planned rules of areas whose source files were edited (not of areas whose spec alone was edited), and the non-removed rules of areas whose source files or spec were edited that no audit event mentions. |
| implement-22 | When a run ends, the assumptions the agents recorded become decision records with origin ai, linked to the rules they name, and the notes leave the inbox, so that they cause no questions. |
| implement-23 | When a run ends done with no blocked area, the skill starts the release skill without arguments and reports its result in the summary. |
| release-17 | The release skill can be started by the model as well as by the user. |
| api-64 | Every command that exits with a non-zero code appends a line with time, command, arguments, exit code and the first message line to `.amber/.state/errors.jsonl`. |
| api-65 | The option `--exit-zero` of `inbox status` makes the command exit 0 whenever it ran, whatever the inbox state is. |

## Assumptions
None.
