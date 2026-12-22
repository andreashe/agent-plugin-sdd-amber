# E00034 – No dialog in resolve, extract and release

- Kind: feature-change
- Date: 2026-12-22
- Source: prompt
- Areas: resolve, extract, release
- Rules: resolve-50, extract-28, extract-29, release-15, release-16
- Decisions: D00111
- Comparison: —
- Relates to: E00033

## Summary
The inbox is the only dialog: resolve, extract and release no longer ask questions in the conversation.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00034.R1 | No skill asks in the conversation when resolving; questions and answers travel through the inbox file. | — (not stated) | prompt | resolve-50 |
| E00034.R2 | Extract reads session history only on the argument and creates missing areas on its own. | — (not stated) | prompt | extract-28, extract-29 |
| E00034.R3 | Release takes the proposed version and changes project files only on request. | — (not stated) | prompt | release-15, release-16 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| resolve-50 | The skill never asks the user in the conversation and never calls the question tool; new questions are written to `questions.md`, and answers are read from there or from an optional answers file. |
| extract-28 | Session history is read only when the user typed the argument `--history`; the skill never asks about it. |
| extract-29 | Areas that the chunks suggest and that do not exist yet are created without asking, and the cost notice never needs a confirmation. |
| release-15 | The skill takes the proposed version or the argument without asking, and for a patch release lists the fixes from the blueprint and read-only git subjects. |
| release-16 | Version numbers in project files change only with the argument `--bump-files`; the release never creates a tag or a commit. |

## Assumptions
None.
