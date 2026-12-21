# D00063 – Inbox command details: add sources, taking requests, archiving answered questions, exit code of write

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: —

## Context
The inbox commands of section 8.4 leave several details open: the name of a note created from outside, what happens to a source name that is not in the header list, what exactly is taken over from a pending `requests.md`, how answered questions are archived and which exit code `inbox status --write` has.

## Decision
- `inbox add` names the file `<source>-<date>-<n>.md`. A `--source` outside the header list (human, extract, review, rebuild, presets, migrate, resolve, hook, external) becomes `source: external` and the name is kept in a first body line `From: <name>`. `external` is added to the header list so such notes validate.
- `take-requests` takes everything after the template's comment; when the comment itself was changed, everything except the title line, so nothing the user wrote is lost. Names `request-<date>-<n>.md` skip numbers used in the inbox or in today's archive folder.
- Answered and dropped questions move to `archive/<date>/questions.md` (appended); when no question is left, `questions.md` is removed from the inbox. A `questions.md` without any question counts as needing `resolve`.
- `inbox status --write` only writes the file and exits with 0; the plain and `--json` calls exit with 0, 10 or 11. Only `--json` and `--write` rewrite `inbox/status.json`.
- A file name outside the inbox, a protected file or an invalid answer exits with 1; a call that is not a valid command line exits with 2.

## Consequences
Notes from outside validate against the header format, no wish is lost when the comment of `requests.md` is edited, and archived question numbers stay unique through the counter.

## Alternatives considered
- Accept any source name in the header: rejected, `validate` would warn about the note.
- Delete `questions.md` content instead of archiving it: rejected, answers must not be lost.
