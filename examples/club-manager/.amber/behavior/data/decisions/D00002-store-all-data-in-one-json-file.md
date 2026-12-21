# D00002 – Store all data in one JSON file

- Status: accepted
- Date: 2026-01-15
- Version: 1.0.0
- Origin: ai
- Supersedes: —
- Rules: data-1, data-5

## Context
The club has one treasurer who works on one laptop and has no database server. The data volume is a few hundred members.

## Decision
All club data is stored in one JSON file that is written to a temporary file first and then moved in place.

## Consequences
Easy to copy as a backup. A crash cannot leave a half-written file. Concurrent use by two people is not supported.

The business reason is stated in the Rationale of the data spec.

## Alternatives considered
- SQLite file - more robust for concurrent use, but needs a schema and migrations for a small club.
- Spreadsheet files - rejected, they were the problem to solve.
