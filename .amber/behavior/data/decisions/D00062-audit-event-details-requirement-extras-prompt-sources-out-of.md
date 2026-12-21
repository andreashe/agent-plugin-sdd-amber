# D00062 – Audit event details: requirement extras, prompt sources, out of scope, architecture rows

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: —

## Context
Section 3.14 and 8.4 fix the event format and the checks, but leave details open: how a source is named for several notes, what a prompt source records, how a requirement is marked out of scope and which status it gets, and how the architecture table marks the winner.

## Decision
- A requirement in the requirements file may carry an optional `note` (for example `merged duplicate`), written in parentheses after the line numbers.
- A prompt source is checked against `.amber/.state/audit-draft-source.md`, but the event records only `prompt` in the column `From source` and the index has `from: null` and no sources. Line numbers are the physical lines of the source file, header included.
- Several notes are given as `inbox:<path>, inbox:<path>` and the same number of `--source-file` values, in the same order. An inbox note is read only from the inbox itself; for an archived path the caller gives `--source-file`, because nothing reads the archive.
- A requirement that is out of scope has `— (out of scope)` as its rules cell and counts as `done`.
- The text fields checked for the user's wording are the summary, the business reason, the requirements and their reasons, the readiness text and the assumptions.
- An architecture event marks the winner in the Result table as `<key> (winner)`, the score `—` for an excluded variant, and may contain a line `Passes agreed: yes|no`; a prescribed technology has the row `— | prescribed by the user`. The trigger is the first `T1`–`T5` in the Question section, otherwise `prescribed`.
- `create_event` in `sdd_amber.audit.events` is the one function that writes events; `audit new`, `arch record` and the rebuild call it.

## Consequences
The event format stays as specified; the details can be read back by the index and by programs. Later blocks (`arch record`, rebuild) pass their texts through the same function and cannot write an event in another form.

## Alternatives considered
- Store the requirement type in the table: rejected, the table columns are fixed by the specification.
- Copy the line numbers of a prompt into the event: rejected, the specification says the column holds `prompt`.
