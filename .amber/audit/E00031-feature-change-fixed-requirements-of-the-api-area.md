# E00031 – Fixed requirements of the api area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: api
- Rules: api-F1, api-F2, api-F3, api-F4, api-F5, api-F6, api-F7, api-F8
- Decisions: —
- Comparison: —
- Relates to: E00015

## Summary
Adds the literal names, formats and wording that the api area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00031.R1 | The program is `sdd-amber` and is started as the bare command by skills. | — (not stated) | prompt | api-F1 |
| E00031.R2 | The exit codes are 0 (pass), 1 (fail), 3 (unverified) and 2 (the command could not run), and the inbox status command uses 0, 10, 11 and 2. | — (not stated) | prompt | api-F2 |
| E00031.R3 | A failing command with `--json` prints `{ "schema": "sdd-amber/error", "schemaVersion": 1, "error": { "code", "message", "ref" } }`. | — (not stated) | prompt | api-F3 |
| E00031.R4 | The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `trust`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|scaffold\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`. | — (not stated) | prompt | api-F4 |
| E00031.R5 | Project commands are argument lists and run only when trusted. | — (not stated) | prompt | api-F5 |
| E00031.R6 | Test results come from a JUnit XML report (precise) or the exit code (coarse), and a rebuild always uses the precise mode. | — (not stated) | prompt | api-F6 |
| E00031.R7 | The ID patterns of references are fixed: areas and layers `[a-z][a-z0-9]*(-[a-z0-9]+)*`, decisions `D\d{5,}`, events `E\d{5,}`, requirements `E\d{5,}\.R\d+`, questions `Q\d+`, comparisons `A\d{5,}`. | — (not stated) | prompt | api-F7 |
| E00031.R8 | Build runs publish their progress in `.amber/progress.json`. | — (not stated) | prompt | api-F8 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| api-F1 | The program is `sdd-amber` and is started as the bare command by skills. |
| api-F2 | The exit codes are 0 (pass), 1 (fail), 3 (unverified) and 2 (the command could not run), and the inbox status command uses 0, 10, 11 and 2. |
| api-F3 | A failing command with `--json` prints `{ "schema": "sdd-amber/error", "schemaVersion": 1, "error": { "code", "message", "ref" } }`. |
| api-F4 | The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `trust`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|scaffold\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`. |
| api-F5 | Project commands are argument lists and run only when trusted. |
| api-F6 | Test results come from a JUnit XML report (precise) or the exit code (coarse), and a rebuild always uses the precise mode. |
| api-F7 | The ID patterns of references are fixed: areas and layers `[a-z][a-z0-9]*(-[a-z0-9]+)*`, decisions `D\d{5,}`, events `E\d{5,}`, requirements `E\d{5,}\.R\d+`, questions `Q\d+`, comparisons `A\d{5,}`. |
| api-F8 | Build runs publish their progress in `.amber/progress.json`. |

## Assumptions
None.
