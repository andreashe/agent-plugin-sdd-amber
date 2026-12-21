---
source: resolve
date: 2026-12-21
kind: question
areas: events, fees, members
---

## Q1 [events] Should a member be told when they move up from the waiting list?
- Select: one
- Context: events-5 moves the first waiting member up when a participant cancels (D00008). The decision does not say whether the member is informed.
- Evidence: .amber/behavior/events/decisions/D00008-waiting-list-moves-up-automatically.md
- Options:
  - a: no notice, the board tells the member by hand
  - b: a line is printed by the cancel command
  - c: a mail is sent
- Suggested: b
- Answer:

## Q2 [fees] Which exports besides format XYZ should the club have?
- Select: many
- Context: A note in the inbox asks for a CSV file of the yearly fee list. The bank format XYZ (fees-F1) stays as it is.
- Evidence: .amber/inbox/request-2026-12-21-1.md
- Options:
  - a: CSV list of billed members
  - b: spreadsheet file
  - c: PDF invoice per member
- Suggested: a
- Answer: a

## Q3 [members] Which address parts should be stored separately?
- Select: text
- Context: The address is one line of text (members-6, a shortcut, D00004). A structured address would make the family detection of members-4 more reliable.
- Evidence: .amber/behavior/members/decisions/D00004-billing-address-as-one-line-of-text.md
- Suggested: street, number, postal code, city
- Answer:
