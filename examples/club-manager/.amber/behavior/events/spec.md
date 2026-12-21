# Events

<!-- amber:area id=events -->

## Purpose
Club events and who takes part. The board needs to know how many people come and who is waiting for a place.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| events-1 | An event has a name, a date and a capacity of at least 1. | implemented | 1.0.0 | test | — |
| events-2 | Only members who have not left can sign up for an event. | implemented | 1.0.0 | test | — |
| events-3 | A sign-up beyond the capacity goes to the waiting list in order of sign-up. | implemented | 1.0.0 | test | — |
| events-4 | Signing up twice for the same event has no further effect. | implemented | 1.0.0 | test | — |
| events-5 | When a confirmed participant cancels, the first member on the waiting list moves up. | planned | — | test | D00008 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| events-1, events-4 | — | not stated | E00001 |
| events-2, events-3 | The club rooms hold a limited number of people; a fair waiting list avoids arguments about places. | derived | E00001 |
| events-5 | Places must not stay empty when somebody cancels. | stated | D00008 |

## Out of scope
Ticket sales. Event reminders by mail.

## Open points
- Cancelling is not built yet. Should the member on the waiting list be told? See question Q1 in `inbox/questions.md`.
