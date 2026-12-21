# Linting

<!-- amber:layer id=linting -->

## Purpose
Linter, formatter and static-analysis rules, language-independent, plus the current tools in a replaceable section.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| linting-1 | Code lines are at most 120 characters and the code has no unused imports. | implemented | 1.0.0 | review | D00011 |

## Current tools (replaceable)
flake8 with max-line-length 120 (replaceable).

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| linting-1 | Readable code is the only documentation the club has. | not stated | D00011 |

## Out of scope
None.

## Open points
None.
