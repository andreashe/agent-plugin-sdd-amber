# D00019 – The Stop hook uses a per-session edit log, not git and not tests

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: hooks-21, hooks-29, hooks-42

## Context
The Stop hook must answer 'did Claude edit code of an area without touching the blueprint?' within about one second.

## Decision
The PostToolUse hook keeps a per-session edit log of the files Claude edited. The Stop hook evaluates that log, maps files to areas, clears the log and reminds at most once per user turn. It neither runs tests nor reads git.

## Consequences
Only Claude's own edits of the session count; the user's manual changes do not. Edits made through shell commands are not in the log (documented limitation).

## Alternatives considered
- `git diff` against `HEAD` – rejected: repeats the reminder while the tree is dirty, blames Claude for the user's edits and fails without git (section 13.2).
- Remember a snapshot of the diff – rejected: works, but is more complex and still depends on git.
- Run the test suite in the hook – rejected: too slow and executes project commands on every turn.
