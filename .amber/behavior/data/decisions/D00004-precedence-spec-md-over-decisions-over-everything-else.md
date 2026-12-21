# D00004 – Precedence: spec.md over decisions over everything else

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-10, release-F2, docs-15

## Context
Outdated information must never win. Specs state the current truth, decisions state history and reasons, and generated or derived files can lag behind.

## Decision
`spec.md` is the current truth, `decisions/` are history and reasons, and everything else comes after them. `CHANGELOG.md`, `docs/` and the source code are outputs, never sources of the blueprint.

## Consequences
Skills and agents read specs first. When docs or code contradict a spec, the spec wins and the difference is a finding, not a spec change.

## Alternatives considered
- Treat the code as the source of truth – rejected: a stronger model rebuilding from old code would treat every flaw of the weaker model as intent (section 1.1).
