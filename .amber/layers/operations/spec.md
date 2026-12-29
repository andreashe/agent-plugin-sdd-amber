# Operations

<!-- amber:layer id=operations -->

## Purpose
How the plugin is distributed, versioned and tested for release. The plugin itself needs no hosting; only the reference integration ships a container image.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| operations-1 | The repository contains a marketplace file so the plugin can be installed from it, and `--plugin-dir` remains the quick local method. | implemented | unreleased | test | D00046 |
| operations-2 | ~~Before a release, `python tests/run.py` passes on Linux, macOS and Windows with Git Bash and `claude plugin validate . --strict` passes.~~ | removed | — | review | D00046, D00145 |
| operations-3 | The plugin version in the manifest is increased with every release, otherwise users do not receive the update. | implemented | unreleased | test | — |
| operations-4 | The launcher `bin/sdd-amber` has the executable bit in the repository; setting it is a git operation that only the user performs. | planned | — | review | D00044 |
| operations-5 | The repository contains a LICENSE file whose identifier is named in the manifest. | implemented | unreleased | test | — |
| operations-6 | The reference integration's container image is built for ARM64 and is the only container image the repository describes. | implemented | unreleased | review | D00052 |
| operations-7 | Before a release the test suite and `claude plugin validate .` pass on the machine of the release, and the testing documentation names the systems on which the suite was run. | implemented | unreleased | review | D00145 |
| operations-8 | The repository fixes the line endings of the launchers, so that a checkout with automatic conversion keeps them usable. | implemented | unreleased | test | D00148 |

## Current tools (replaceable)
- `claude plugin validate .` and `claude --plugin-dir .` for local checks.
- `claude plugin marketplace add` and `claude plugin install sdd-amber@sdd-amber-marketplace` for installation from the repository.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| operations-1, operations-2, operations-3, operations-4, operations-5, operations-6 | Users must receive updates and be able to install from the repository, and the build must stay reproducible. | stated | D00046 |
| operations-7 | A claim about a system nobody tested misleads users. | derived | D00145 |
| operations-8 | A launcher with the wrong line endings does not start, and every hook fails. | derived | D00148 |

## Out of scope
Hosting a service, telemetry and automatic updates.

## Open points
None.
