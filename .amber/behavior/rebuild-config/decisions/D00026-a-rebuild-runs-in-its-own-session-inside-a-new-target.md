# D00026 – A rebuild runs in its own session inside a new target directory

- Status: superseded by D00121
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: rebuild-config-11, rebuild-config-F2

## Context
A rebuild writes many files. Running it from the old project and writing to a sibling directory would put every write outside the project.

## Decision
`rebuild-config` runs in the source project, writes `rebuild.md` and scaffolds a new target directory containing a copy of the blueprint. The rebuild then runs in a new Claude Code session opened in the target directory. The old code is never overwritten in place.

## Consequences
All writes stay inside the session's project, the hooks protect exactly the directory being built, and the new project has its own blueprint from the first minute.

## Alternatives considered
- Run from the old project and write to `../target` – rejected: every write is outside the project, hooks look at the wrong blueprint, constant permission prompts (section 13.2).
