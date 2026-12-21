# Members

<!-- amber:area id=members -->

## Purpose
Who is a member of the club and how membership changes over time. The treasurer and the board need a reliable member list as the basis for billing and events.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| members-1 | A member has a name, a birth year, a billing address, a join date and optionally an IBAN. | implemented | 1.0.0 | test | — |
| members-2 | A member is a child in a year when the year minus the birth year is less than 18, otherwise an adult. | implemented | 1.0.0 | test | — |
| members-3 | A member who leaves keeps the record and gets a leave date. | implemented | 1.0.0 | test | D00005 |
| members-4 | A family is a group of members with the same billing address; children count as family members. | implemented | unreleased | test | D00006 |
| members-5 | ~~A member who leaves is deleted from the member list.~~ | removed | 1.0.0 | test | D00005 |
| members-6 | The billing address is stored as one line of text. | shortcut | 1.0.0 | test | D00004 |
| members-7 | A member needs a non-empty name and a birth year between 1900 and the current year; otherwise adding the member fails. | implemented | 1.0.0 | test | — |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| members-1, members-7 | The treasurer needs these details to bill members and to reach them; a record without a name is useless for billing. | derived | E00001 |
| members-2 | The club charges children less than adults, so it must know who counts as a child. | stated | E00001 |
| members-3, members-5 | Former members must stay visible in old invoices and statistics, so records are never deleted. | stated | D00005 |
| members-4 | The club wants to give families with several members a discount and needs a clear definition of a family. | stated | E00002 |
| members-6 | A structured address was not needed so far; one line is enough for the letters the treasurer prints. | derived | D00004 |

## Out of scope
Login accounts for members. Sending mail to members.

## Open points
- Should the address be split into street and city? See question Q3 in `inbox/questions.md`.
