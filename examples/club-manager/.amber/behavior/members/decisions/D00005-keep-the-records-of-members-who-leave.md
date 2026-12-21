# D00005 – Keep the records of members who leave

- Status: accepted
- Date: 2026-02-20
- Version: 1.0.0
- Origin: user
- Supersedes: —
- Rules: members-3, members-5

## Context
The first version deleted members who left. Old invoices then pointed to unknown member numbers.

## Decision
A member who leaves keeps the record and gets a leave date. Records are never deleted.

## Consequences
The member list contains former members; queries must filter by leave date.

## Alternatives considered
- Archive file for former members - rejected, two files would have to be kept consistent.
