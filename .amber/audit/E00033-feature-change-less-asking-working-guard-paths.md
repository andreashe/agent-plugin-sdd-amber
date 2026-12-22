# E00033 – Less asking, working guard paths

- Kind: feature-change
- Date: 2026-12-22
- Source: prompt
- Areas: hooks, implement, init, presets, resolve
- Rules: hooks-65, implement-20, implement-21, init-24, init-25, presets-26, resolve-49
- Decisions: D00105, D00106, D00107, D00108, D00109, D00110
- Comparison: —
- Relates to: E00032

## Summary
Repairs problems found in a real run: guard path names, readiness false positive, fewer questions, no dialog in init and implement.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00033.R1 | A project reached through a folder link counts as the project for the write guard. | — (not stated) | prompt | hooks-65 |
| E00033.R2 | Words about error behavior inside a sentence do not fail the readiness check of a feature. | — (not stated) | prompt | implement-20 |
| E00033.R3 | An implement run picks and trusts its test command without any dialog. | — (not stated) | prompt | implement-21 |
| E00033.R4 | The init skill needs no argument and asks nothing, and stores a detected test setup with trust. | — (not stated) | prompt | init-24, init-25 |
| E00033.R5 | A language preset without a known language leaves no question behind and completes later. | — (not stated) | prompt | presets-26 |
| E00033.R6 | The resolver decides conventional choices itself and asks only about unrankable readings. | — (not stated) | prompt | resolve-49 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| hooks-65 | A path counts as outside the project only when it is outside both by its written form and after symbolic links and junctions are resolved. |
| implement-20 | A readiness point fails only when a line, or the value after a label on a line, starts with "not ready", "not passed" or "failed", or when a task-list box is unticked; the same words inside a sentence do not fail it. |
| implement-21 | When no test command is configured, the run chooses one itself from the project files, otherwise from the language named in the technology layer, stores it with test paths and records command trust for it without asking; the choice is named in the start summary. |
| init-24 | The skill needs no argument and asks the user nothing: it creates the standard files and reference blocks and ends with a summary. |
| init-25 | When project files show a test command, the skill stores it with the test paths in `amber.json` and records command trust for it without asking, and names both in the summary. |
| presets-26 | When no supported language is known, installing `linting` installs the rules, states "none chosen yet" for the tools and writes no question; installing it again once a language is known (project files or the technology layer) fills in the tools. |
| resolve-49 | The resolver decides every open point that has a conventional or simplest reading and records the decision; it writes a question only for readings that differ clearly and cannot be ranked, contradictions with existing rules or user decisions, incompatible data changes, and literal wording only the user can give. |

## Assumptions
None.
