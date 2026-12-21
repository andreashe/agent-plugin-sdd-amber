# Linting rules

<!-- amber:layer id=linting -->

## Purpose
Language-independent quality rules for the project's code and the tools currently chosen for them. If the language changes in a rebuild, the rules stay and the tools are replaced.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| linting-1 | A linter and a formatter run after every file change, and no warnings are allowed. | planned | — | review | — |
| linting-2 | Consistent formatting is enforced by the formatter, not by review. | planned | — | review | — |
| linting-3 | Tools are project development dependencies installed with the language's package manager and are never installed globally. | planned | — | review | — |
| linting-4 | Tool configuration lives in the repository. | planned | — | review | — |
| linting-5 | Heavy analysis tools (for example SonarQube) are not run on every edit; they belong to `review` or to continuous integration, and their findings may be put into the inbox. | planned | — | review | — |

## Current tools (replaceable)
Chosen per language, see decision.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| linting-1, linting-2, linting-3, linting-4, linting-5 | Consistent, warning-free code is easier to review and to rebuild, and edits stay fast when only light tools run on every change. | derived | — |

## Out of scope
Heavy static analysis on every edit.

## Open points
None.
