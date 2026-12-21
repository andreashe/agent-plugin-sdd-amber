# Data

<!-- amber:area id=data -->

## Purpose
The domain model and the data that must survive a rebuild: members, events and their sign-ups, stored in one file.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| data-1 | All club data is stored in one JSON file; its location comes from the environment variable CLUB_DATA, default club-data.json in the current folder. | implemented | 1.0.0 | test | D00002 |
| data-2 | Member numbers and event numbers are positive integers; a number is never reused, also not after the member left. | implemented | 1.0.0 | test | — |
| data-3 | Dates are stored as ISO dates (YYYY-MM-DD). | implemented | 1.0.0 | test | — |
| data-4 | A data file with `"version": 1` stays readable by every later version; a file with another version is refused with an error. | implemented | 1.0.0 | test | — |
| data-5 | Saving never leaves a half-written data file behind. | implemented | 1.0.0 | review | D00002 |

## Entities
- **Member**: number, name, birth year, billing address, join date, leave date (empty while active), IBAN (optional).
- **Event**: number, name, date, capacity, participants (member numbers), waiting list (member numbers, in order).
- A member can take part in many events; an event has many participants.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| data-1, data-5 | The treasurer keeps the club data on one laptop and copies the file as a backup; one plain file is easy to copy and cannot be damaged half-way. | derived | D00002 |
| data-2 | Old invoices and bank references contain member numbers; a reused number would point to the wrong person. | stated | E00001 |
| data-3, data-4 | — | not stated | E00001 |

## Out of scope
Multi-user access. Databases.

## Open points
None.
