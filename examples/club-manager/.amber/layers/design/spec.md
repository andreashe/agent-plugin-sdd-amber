# Design

<!-- amber:layer id=design -->

## Purpose
How the software looks: colors, fonts, spacing, components. Appearance belongs here, never into behavior.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| design-1 | The command line output is plain text without colors, emoji or table drawing. | implemented | 1.0.0 | review | D00010 |
| design-2 | One output line shows one fact, so that lines can be copied into other tools. | implemented | 1.0.0 | review | D00010 |

## Current tools (replaceable)
None; the output is plain text.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| design-1, design-2 | The treasurer pastes output into mails and spreadsheets; decoration gets in the way. | stated | D00010 |

## Out of scope
None.

## Open points
None.
