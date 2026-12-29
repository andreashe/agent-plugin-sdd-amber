# Design

<!-- amber:layer id=design -->

## Purpose
Not applicable in the visual sense: the plugin has no graphical interface. This layer only records how its text output looks in a terminal; the wording of messages belongs to `copy`.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| design-1 | Human-readable output is plain text that stays readable without colors, without cursor control and at any terminal width. | implemented | unreleased | review | — |
| design-2 | Tables in Markdown files and in command output use the same column order as defined in the blueprint formats. | implemented | unreleased | review | — |
| design-3 | ~~Diagrams in documentation are ASCII diagrams that render in any viewer.~~ | removed | — | review | D00147 |

## Current tools (replaceable)
None; no design tools are used.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| design-1, design-2, design-3 | Output is read in terminals, editors and logs of every kind, so it must not depend on terminal features. | derived | D00015 |

## Out of scope
Graphical interfaces, icons and screenshots.

## Open points
None.
