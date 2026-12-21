# Tech

<!-- amber:layer id=tech -->

## Purpose
Language, frameworks, database and architecture style, with the reasons for them (classic architecture decisions).

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| tech-1 | The software is written in Python 3.9 or newer and uses only the standard library. | implemented | 1.0.0 | review | D00009 |
| tech-2 | The code has one package per area under src/, named like the area; packages use each other only through their public functions. | implemented | 1.0.0 | review | — |

## Current tools (replaceable)
Python 3.9+, JSON file, unittest.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| tech-1 | The treasurer's laptop has Python but no internet access for installing packages. | stated | D00009 |
| tech-2 | A new helper can find the code of an area from its name. | derived | D00009 |

## Out of scope
None.

## Open points
None.
