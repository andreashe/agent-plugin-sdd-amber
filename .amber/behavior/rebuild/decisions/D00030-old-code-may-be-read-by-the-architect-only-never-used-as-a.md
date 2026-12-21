# D00030 – Old code may be read by the architect only, never used as a template

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: rebuild-37

## Context
The point of a rebuild is that the old code's flaws are not inherited. The architect may still need to see how data is stored.

## Decision
With `old-code: reference-only` only the `amber-architect` agent may read files under the source path; with `none` nobody may. Nobody may write there. The test writer and the implementer never read old code. This is enforced by the guard hook for file tools and best-effort for Bash.

## Consequences
Reading old code through a shell command can bypass the guard; this is a documented residual risk.

## Alternatives considered
- Allow all agents to read old code – rejected: it would become a template.
