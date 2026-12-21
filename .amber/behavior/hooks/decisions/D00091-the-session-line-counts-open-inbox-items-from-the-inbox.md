# D00091 – The session line counts open inbox items from the inbox summary; status.json is written without the git listing

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-19, hooks-20

## Context
Section 6.6 shows `3 open inbox items (2 unanswered questions)` without defining the count. Regenerating `status.json` through the full collection also runs a read-only `git status`, which can be slow in a big repository, and `status.json` has no field for it.

## Decision
Open inbox items are the unprocessed note files plus the numbered questions that are unanswered, answered or invalid plus one when requests wait to be taken. The parenthesis appears when questions are unanswered. `.amber/status.json` is written with `collect(..., with_git=False)` by every caller, so `changedWithoutArea` stays `null` there; `status --json` still lists the files (it computes them live).

## Consequences
The hook stays within its time budget on large repositories. `status.json` never contained the changed-files list (only the detailed `status --json` does).

## Alternatives considered
- Run `git status` with a short timeout in the hook – rejected: the result would be missing at random.
