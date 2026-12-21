# Integrations

<!-- amber:area id=integrations -->

## Purpose
External things the club manager uses: the environment, the bank portal and the files it exchanges with them.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| integrations-1 | The environment variable CLUB_DATA, when set, names the data file. | implemented | 1.0.0 | test | — |
| integrations-2 | The software never contacts the bank; the treasurer uploads the export file in the bank portal by hand. | implemented | 1.0.0 | review | — |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| integrations-1 | — | not stated | E00001 |
| integrations-2 | The club does not want to store bank credentials on the laptop. | stated | E00001 |

## Out of scope
Sending mail. Any network access.

## Open points
None.
