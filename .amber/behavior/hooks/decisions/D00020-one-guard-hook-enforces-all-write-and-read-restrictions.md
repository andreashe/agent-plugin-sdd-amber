# D00020 – One guard hook enforces all write and read restrictions

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: hooks-43, hooks-46, hooks-61, hooks-F4, api-50

## Context
Agent frontmatter cannot restrict file writes by path or Bash by pattern, so the restrictions of the agents, the test lock and the run protection are not enforceable there.

## Decision
One `PreToolUse` hook (`sdd-amber hook pre-tool`) enforces every write and read restriction through four policies: script-owned files, test protection, plugin-agent write areas, and run in progress. It only ever denies and never allows. Bash commands are analysed on a best-effort basis; what it cannot see is caught afterwards by fingerprints and hash checks.

## Consequences
The guard is used in rebuild phases 2–7, for the plugin's agents at all times, and for the manual test lock. The documentation states the Bash limitation plainly.

## Alternatives considered
- A single on/off lock for phases 3–4 – rejected: the test writer of the next area could not work while it is on (section 13.2).
- Restrictions in agent frontmatter – rejected: not possible per path or pattern.
