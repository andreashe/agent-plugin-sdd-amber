# E00002 – Family discount

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: fees, members
- Rules: fees-7, fees-8, members-4
- Decisions: D00006
- Comparison: —
- Relates to: —

## Summary
A discount for large families on the yearly fee, where children count towards the family size.

## Business reason
The club wants to keep large families as members; several families left because the total fee was too high. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00002.R1 | A family of at least three members receives a 20% reduction of its total yearly fee. | see business reason | prompt | fees-7 |
| E00002.R2 | Children are members of the family for this reduction. | Families with children are the group that left because of cost. | prompt | members-4 |
| E00002.R3 | The reduction is calculated after the half-year reduction of members who joined late in the year. | see business reason | prompt | fees-8 |

## Readiness
Path A, checked by Claude. Decided by default: the family discount is applied after the half-year reduction.

## Derived rules
| Rule | Text when recorded |
|---|---|
| fees-7 | Families with 3 or more members get 20% off their total yearly fee. |
| fees-8 | The family discount is applied after the half-year reduction. |
| members-4 | A family is a group of members with the same billing address; children count as family members. |

## Assumptions
- A family is the group of members with the same billing address (E00002.R2; the request gave no definition).
