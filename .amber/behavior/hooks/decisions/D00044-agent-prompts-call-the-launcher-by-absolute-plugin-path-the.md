# D00044 – Agent prompts call the launcher by absolute plugin path; the exec bit is a user action

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-17, tech-4, operations-4

## Context
Verified in B01 (V4): a bare command from `bin/` is documented for the Bash tool's shell, not explicitly for subagents or Windows. `${CLAUDE_PLUGIN_ROOT}` is substituted in agent bodies (with forward slashes on Windows). The launcher file needs the executable bit, and the build performs no git writes.

## Decision
Skills use the bare command `sdd-amber`. Agent prompts use `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber"`. This is the documented fallback of section 0.2 (V4). A test checks that `bin/sdd-amber` starts with a shebang; the final report asks the user to run `git update-index --chmod=+x bin/sdd-amber` before the first commit.

## Consequences
Agents do not depend on the undocumented PATH behavior in subagents. The exec bit is a git write that only the user performs.

## Alternatives considered
- Bare command everywhere – rejected: undocumented for subagents and Windows.
- Absolute path everywhere – rejected: skills run in the main conversation where the bare command is documented and keeps permission rules stable.
