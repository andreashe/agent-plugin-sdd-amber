# Fees

<!-- amber:area id=fees -->

## Purpose
What members pay and when. The treasurer needs correct yearly amounts and a file the bank accepts for direct debits.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| fees-1 | A child pays 30 EUR per year. | implemented | 1.0.0 | test | — |
| fees-2 | An adult pays 60 EUR per year. | implemented | 1.0.0 | test | — |
| fees-3 | Members joining from July onwards pay half the yearly fee in their join year. | implemented | 1.2.0 | test | D00003 |
| fees-4 | ~~Fees are billed pro rata per month.~~ | removed | 1.0.0 | test | D00001, D00003 |
| fees-5 | A member who left before the billing year started is not billed. | implemented | 1.0.0 | test | — |
| fees-6 | Fee calculation for 10,000 members finishes within 2 seconds. | implemented | unreleased | review | — |
| fees-7 | Families with 3 or more members get 20% off their total yearly fee. | planned | — | test | D00006 |
| fees-8 | The family discount is applied after the half-year reduction. | planned | — | test | D00006 |
| fees-9 | Members without an IBAN are billed but left out of the bank export. | implemented | 1.1.0 | test | — |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| fees-F1 | The bank export uses format XYZ exactly as in `attachments/bank-xyz.md`. | implemented | 1.1.0 | test | user instruction, session 2026-03-10 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| fees-1, fees-2 | — | not stated | E00001 |
| fees-3, fees-4 | Members who join late in the year should not pay for months they cannot use; two tiers keep the billing simple for the treasurer, which monthly billing did not. | stated | D00003 |
| fees-5 | A member who left must not receive an invoice for a year in which they no longer belong to the club. | derived | E00001 |
| fees-6 | The club expects to grow; the yearly billing run must stay usable for much larger clubs. | derived | E00001 |
| fees-7, fees-8 | The club wants to keep large families as members; families had left because the total cost was too high. | stated | E00002 |
| fees-9 | The bank rejects a payment without an account number, so such members are collected by other means. | derived | E00001 |
| fees-F1 | The house bank accepts only format XYZ for direct debits. | stated | E00001 |

## Out of scope
Online payment. Reminders for unpaid fees.

## Open points
- The order of the family discount and the half-year reduction was settled by default, see D00006.
