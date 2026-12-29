# Linting rules

<!-- amber:layer id=linting -->

## Purpose
Language-independent quality rules for the plugin's code and the tools currently chosen for them. The rules follow the built-in preset `linting`; if the language changes in a rebuild, the rules stay and the tools are replaced.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| linting-1 | ~~A linter and a formatter run after every file change, and no warnings are allowed.~~ | removed | — | review | D00058, D00146 |
| linting-2 | ~~Consistent formatting is enforced by the formatter, not by review.~~ | removed | — | review | D00058, D00146 |
| linting-3 | ~~Tools are project development dependencies of the language's package manager and are never installed globally.~~ | removed | — | review | D00058, D00146 |
| linting-4 | ~~Tool configuration lives in the repository.~~ | removed | — | review | D00058, D00146 |
| linting-5 | Heavy analysis tools are not run on every edit; they belong to `review` or to continuous integration, and their findings may be put into the inbox. | implemented | unreleased | review | D00058 |
| linting-6 | No linting or formatting tool becomes a runtime dependency of the plugin. | implemented | unreleased | test | D00013 |
| linting-7 | The shell launcher passes a POSIX syntax check, and every JSON file in the repository parses. | implemented | unreleased | test | D00014 |
| linting-8 | The test suite checks every Python file for valid syntax, unused imports, tabs, trailing blanks and a final line break; a finding fails the suite. | implemented | unreleased | test | D00146 |
| linting-9 | A third-party linter or formatter is allowed only as a development tool with its settings in the repository; running, testing and changing the plugin never needs one. | implemented | unreleased | review | D00146 |

## Current tools (replaceable)
- Python: the style check in `tests/test_repository.py`, standard library only.
- Shell scripts: the shell's own syntax check (`sh -n`), run by the same tests.
- Lint on edit is switched off in `amber.json`; the test suite covers it.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| linting-1, linting-2, linting-3, linting-4, linting-5, linting-6, linting-7 | Consistent, warning-free code is easier to review and rebuild, and the plugin must not depend on tools at runtime. | stated | D00058 |
| linting-8 | Clean code is easier to review, and checking it must not need an installation. | derived | D00146 |
| linting-9 | Clean code is easier to review, and checking it must not need an installation. | derived | D00146 |

## Out of scope
Heavy static analysis on every edit.

## Open points
None.
