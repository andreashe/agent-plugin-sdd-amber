# D00010 – Everything undecided goes to the inbox; only `resolve` empties it

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: resolve-1, resolve-6, data-F2, data-F3

## Context
Uncertain points must not silently become rules. People and skills need one place where open items collect, and one process that turns them into decisions.

## Decision
`.amber/inbox/` holds everything that is not decided yet: human notes, wishes in `requests.md`, extraction findings, review reports, rebuild assumptions, preset conflicts and migration notes. Skills and agents write there; only `resolve` processes and archives its content. Uncertain points never go directly into a spec.

## Consequences
The human stays in the loop for meaning. `rebuild-config` stops while the inbox is not empty, unless the user overrides explicitly. The archive is never read again.

## Alternatives considered
- Write uncertain findings straight into specs – rejected: the human stays in the loop for meaning (section 1.3, principle 10).
- Let each skill clean up its own inbox files – rejected: one process keeps de-duplication and numbering consistent.
