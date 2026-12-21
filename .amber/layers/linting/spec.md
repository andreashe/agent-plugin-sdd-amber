# Linting rules

<!-- amber:layer id=linting -->

## Purpose
Language-independent quality rules for the plugin's code and the tools currently chosen for them. The rules follow the built-in preset `linting`; if the language changes in a rebuild, the rules stay and the tools are replaced.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| linting-1 | A linter and a formatter run after every file change, and no warnings are allowed. | planned | — | review | D00058 |
| linting-2 | Consistent formatting is enforced by the formatter, not by review. | planned | — | review | D00058 |
| linting-3 | Tools are project development dependencies of the language's package manager and are never installed globally. | planned | — | review | D00058 |
| linting-4 | Tool configuration lives in the repository. | planned | — | review | D00058 |
| linting-5 | Heavy analysis tools are not run on every edit; they belong to `review` or to continuous integration, and their findings may be put into the inbox. | planned | — | review | D00058 |
| linting-6 | No linting or formatting tool becomes a runtime dependency of the plugin. | planned | — | test | D00013 |
| linting-7 | The shell launcher passes a POSIX syntax check, and every JSON file in the repository parses. | planned | — | test | D00014 |

## Current tools (replaceable)
- Python: Ruff (lint and format), configured in the repository, installed only as a development tool by the developer.
- Shell launcher: the shell's own syntax check (`sh -n`), and `shellcheck` where available.
- Lint on edit is switched off in `amber.json` until the user has chosen and trusted the commands.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| linting-1, linting-2, linting-3, linting-4, linting-5, linting-6, linting-7 | Consistent, warning-free code is easier to review and rebuild, and the plugin must not depend on tools at runtime. | stated | D00058 |

## Out of scope
Heavy static analysis on every edit.

## Open points
The Python tool choice (Ruff) is a proposal; the user confirms it before `lintOnEdit` is switched on.
