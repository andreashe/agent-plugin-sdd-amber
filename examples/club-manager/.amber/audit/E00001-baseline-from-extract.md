# E00001 – From extract

- Kind: baseline
- Date: 2026-12-21
- Source: extract
- Areas: api, data, events, fees, integrations, members, design, tech, copy, operations, docs, linting
- Rules: api-1, api-2, api-3, api-4, api-5, api-6, data-1, data-2, data-3, data-4, data-5, events-1, events-2, events-3, events-4, fees-1, fees-2, fees-3, fees-5, fees-6, fees-9, fees-F1, integrations-1, integrations-2, members-1, members-2, members-3, members-6, members-7, design-1, design-2, tech-1, tech-2, copy-1, copy-2, operations-1, docs-1, linting-1
- Decisions: D00001, D00002, D00003, D00004, D00005, D00007, D00009, D00010, D00011, D00012, D00013
- Comparison: —
- Relates to: —

## Summary
Rules and layer choices confirmed from the existing spreadsheet process and the first version of the program.

## Derived rules
| Rule | Text when recorded |
|---|---|
| api-1 | `club member add --name N --birth-year Y --address A --joined D [--iban I]` prints `Member <number> added.` and exits with 0. |
| api-2 | `club member leave <number> <date>` prints `Member <number> left.` and exits with 0. |
| api-3 | `club fees --year Y` prints one line `<number> <name>: <amount> EUR` per billed member with two decimals. |
| api-4 | `club export-bank --year Y --out FILE` writes the bank export to FILE and prints `Exported <n> payments.`. |
| api-5 | `club event add <name> <date> --capacity N` prints `Event <number> added.`; `club event signup <event> <member>` prints `Signed up.`, `On the waiting list.` or `Already signed up.`. |
| api-6 | A command that fails writes `error: <message>` to the error stream, changes no data and exits with 2. |
| data-1 | All club data is stored in one JSON file; its location comes from the environment variable CLUB_DATA, default club-data.json in the current folder. |
| data-2 | Member numbers and event numbers are positive integers; a number is never reused, also not after the member left. |
| data-3 | Dates are stored as ISO dates (YYYY-MM-DD). |
| data-4 | A data file with `"version": 1` stays readable by every later version; a file with another version is refused with an error. |
| data-5 | Saving never leaves a half-written data file behind. |
| events-1 | An event has a name, a date and a capacity of at least 1. |
| events-2 | Only members who have not left can sign up for an event. |
| events-3 | A sign-up beyond the capacity goes to the waiting list in order of sign-up. |
| events-4 | Signing up twice for the same event has no further effect. |
| fees-1 | A child pays 30 EUR per year. |
| fees-2 | An adult pays 60 EUR per year. |
| fees-3 | Members joining from July onwards pay half the yearly fee in their join year. |
| fees-5 | A member who left before the billing year started is not billed. |
| fees-6 | Fee calculation for 10,000 members finishes within 2 seconds. |
| fees-9 | Members without an IBAN are billed but left out of the bank export. |
| fees-F1 | The bank export uses format XYZ exactly as in `attachments/bank-xyz.md`. |
| integrations-1 | The environment variable CLUB_DATA, when set, names the data file. |
| integrations-2 | The software never contacts the bank; the treasurer uploads the export file in the bank portal by hand. |
| members-1 | A member has a name, a birth year, a billing address, a join date and optionally an IBAN. |
| members-2 | A member is a child in a year when the year minus the birth year is less than 18, otherwise an adult. |
| members-3 | A member who leaves keeps the record and gets a leave date. |
| members-6 | The billing address is stored as one line of text. |
| members-7 | A member needs a non-empty name and a birth year between 1900 and the current year; otherwise adding the member fails. |
| design-1 | The command line output is plain text without colors, emoji or table drawing. |
| design-2 | One output line shows one fact, so that lines can be copied into other tools. |
| tech-1 | The software is written in Python 3.9 or newer and uses only the standard library. |
| tech-2 | The code has one package per area under src/, named like the area; packages use each other only through their public functions. |
| copy-1 | Messages are English, short, and say "member", never "user". |
| copy-2 | An error message says what is wrong and what the user can do about it. |
| operations-1 | The software runs as a command on the treasurer's laptop; there is no server. |
| docs-1 | The README explains the install-free start and the commands member add, fees and export-bank. |
| linting-1 | Code lines are at most 120 characters and the code has no unused imports. |
