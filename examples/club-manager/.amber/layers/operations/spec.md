# Operations

<!-- amber:layer id=operations -->

## Purpose
Hosting, containers, deployment and environments.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| operations-1 | The software runs as a command on the treasurer's laptop; there is no server. | implemented | 1.0.0 | review | — |
| operations-2 | The treasurer copies the data file to a backup folder before every billing run. | planned | — | review | — |

## Current tools (replaceable)
None.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| operations-1 | The club has no one who could run a server. | stated | D00002 |
| operations-2 | A wrong billing run must be undoable. | derived | D00002 |

## Out of scope
None.

## Open points
None.
