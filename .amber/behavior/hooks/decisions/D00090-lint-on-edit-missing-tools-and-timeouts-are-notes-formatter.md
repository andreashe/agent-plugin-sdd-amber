# D00090 – Lint on edit: missing tools and timeouts are notes, formatter failures count as lint problems

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-24, hooks-25, hooks-27, hooks-28

## Context
Section 6.4 names the cases linter non-zero exit, missing tool and loop protection. It does not cover a formatter that exits non-zero, a command that times out, or where the counters live.

## Decision
A formatter that exits non-zero (for example on a syntax error) is a lint problem; its output joins the linter's output and the combined text is cut to 4,000 characters (the marker line `[output cut to 4000 characters]` follows the cut). A command that exceeds 60 seconds is killed and reported once as a note, not counted as a failure. The failure counters and the list of missing tools live in `.amber/.state/lint-<session>.json`; the note about a missing tool appears once per tool and session, and the lint step still tries the other command.

## Consequences
A broken formatter blocks the edit with its message, which tells Claude what is wrong. A hung tool costs at most 60 seconds per command and never blocks.

## Alternatives considered
- Ignore a failing formatter – rejected: a syntax error would be found only by the linter, or not at all.
