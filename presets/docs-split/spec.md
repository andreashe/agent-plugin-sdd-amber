# Documentation rules

<!-- amber:layer id=docs -->

## Purpose
Rules for how the project's documentation is structured. The documentation itself lives in `docs/` and is an output, never a source.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| docs-1 | Documentation lives in `docs/`, split into `docs/developer/` (everything a developer needs to extend the software) and `docs/user/` (how to use it). | planned | — | review | — |
| docs-2 | Each of the two folders has an `index.md` that lists all its documents with one-line descriptions. | planned | — | review | — |
| docs-3 | The root `README.md` stays short: what the software is, installation, the main commands or usage, and links into `docs/` for everything deeper. | planned | — | review | — |
| docs-4 | Documentation is an output: user documentation derives from `behavior/`, developer documentation from `layers/tech` and the code, and both are updated whenever behavior or architecture changes. | planned | — | review | — |

## Current tools (replaceable)
- Markdown files in `docs/user/` and `docs/developer/`.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| docs-1, docs-2, docs-3 | Users and developers need different documentation, each with a short entry page, so that they find what they need quickly. | derived | — |
| docs-4 | Documentation that is derived from the blueprint and the code cannot drift away from them. | derived | — |

## Out of scope
Marketing pages and translations.

## Open points
None.
