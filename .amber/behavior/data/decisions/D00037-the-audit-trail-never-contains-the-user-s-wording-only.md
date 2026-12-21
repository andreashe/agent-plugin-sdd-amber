# D00037 – The audit trail never contains the user's wording, only summaries, requirements and references

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-81, data-82, data-F5

## Context
The audit must show what was asked for, but not in the user's exact words.

## Decision
An event contains a freshly written summary, atomic requirements in new wording, and references (line numbers) into the archived source note. The CLI rejects a requirement equal to a source line or sharing eight or more consecutive words with it. Literal values the user gave (numbers, names, formats, commands) are kept exactly.

## Consequences
The archived note keeps the original text for as long as the user keeps the archive; the audit does not depend on it.

## Alternatives considered
- Quote the request verbatim in the event (revision 1) – replaced by user request (section 13.1).
