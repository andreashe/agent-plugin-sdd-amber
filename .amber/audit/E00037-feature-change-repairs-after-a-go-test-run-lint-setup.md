# E00037 – Repairs after a Go test run: lint setup, review rules, write lock

- Kind: feature-change
- Date: 2026-12-22
- Source: prompt
- Areas: hooks, implement, presets, data, api, status
- Rules: hooks-68, implement-26, implement-27, presets-27, presets-28, data-94, api-66, status-31
- Decisions: D00118, D00119, D00120
- Comparison: —
- Relates to: E00036

## Summary
Waiting agents no longer pause runs; implement sets up pending preset tools and confirms review-verified rules; one write lock keeps parallel processes consistent.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00037.R1 | Waiting for an agent that works on the current step does not pause the run. | — (not stated) | prompt | hooks-68 |
| E00037.R2 | Rules that only a review can confirm are checked by the run's reviewer and become implemented when no finding about them stays open. | — (not stated) | prompt | implement-26 |
| E00037.R3 | Preset tools that were never installed are installed by the run, and the project lint check must pass. | — (not stated) | prompt | implement-27 |
| E00037.R4 | Lint on edit stays off until the lint tool is installed. | — (not stated) | prompt | presets-27 |
| E00037.R5 | A language preset installed before the language was known receives its tools when a run starts. | — (not stated) | prompt | presets-28 |
| E00037.R6 | Simultaneous writers never lose updates or duplicate IDs. | — (not stated) | prompt | data-94 |
| E00037.R7 | A skill's result file accepts plain file paths and plain IDs. | — (not stated) | prompt | api-66 |
| E00037.R8 | The inbox status file stays current after commands that move inbox files. | — (not stated) | prompt | status-31 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| hooks-68 | While a run is running and has made no progress since the previous block, the stop check allows the stop; it pauses the run with the reason 'stopped without progress' unless the current step was handed out and the run is not stalled, in which case the run keeps running. |
| implement-26 | While the review loop is on, the planned rules verified by review (of areas of ready features and of all layers) are given to the reviewer to check; when the run ends, those that no open finding names are set to implemented, the others stay planned. |
| implement-27 | When an installed preset has setup commands that never ran, the run gets a tools step before the docs step whose gate requires the project lint check to pass and the tests to stay green; on success the settings that waited for the setup are switched on; a tools step that keeps failing is skipped and does not block the run. |
| presets-27 | Installing `linting` stores lint rules and a project-wide lint command in `amber.json` and records command trust only after the user confirmed the commands; lint on edit is switched on at once only when the setup ran, otherwise it waits with the setup until the setup ran. |
| presets-28 | When an implement run starts, every installed language preset whose tools were never chosen gets the tools of the known language, also when its tools section holds other text, without a question. |
| data-94 | Processes that change blueprint files at the same time never lose an update and never give out the same ID twice; a crashed process leaves no lock behind. |
| api-66 | `last-run` takes a plain path as a file reference and a plain ID as the reference of its kind. |
| status-31 | `inbox/status.json` is rewritten by every command that changes inbox files, and an area list in a note header may be written with or without square brackets. |

## Assumptions
None.
