# Api

<!-- amber:area id=api -->

## Purpose
The interfaces the club manager offers: the command line `club` and the bank export file. There is no REST interface, so there is no `openapi.json` and `api-diff` has nothing to compare (it reports none).

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| api-1 | `club member add --name N --birth-year Y --address A --joined D [--iban I]` prints `Member <number> added.` and exits with 0. | implemented | 1.0.0 | test | — |
| api-2 | `club member leave <number> <date>` prints `Member <number> left.` and exits with 0. | implemented | 1.0.0 | test | — |
| api-3 | `club fees --year Y` prints one line `<number> <name>: <amount> EUR` per billed member with two decimals. | implemented | 1.0.0 | test | — |
| api-4 | `club export-bank --year Y --out FILE` writes the bank export to FILE and prints `Exported <n> payments.`. | implemented | 1.0.0 | test | — |
| api-5 | `club event add <name> <date> --capacity N` prints `Event <number> added.`; `club event signup <event> <member>` prints `Signed up.`, `On the waiting list.` or `Already signed up.`. | implemented | 1.0.0 | test | — |
| api-6 | A command that fails writes `error: <message>` to the error stream, changes no data and exits with 2. | implemented | 1.0.0 | test | D00007 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| api-1, api-2, api-3, api-4, api-5 | The treasurer works on the command line and wants short messages that can be checked at a glance. | derived | E00001 |
| api-6 | Scripts that call the club manager must be able to tell a failure from success. | stated | D00007 |

## Out of scope
REST interface. Graphical user interface.

## Open points
None.
