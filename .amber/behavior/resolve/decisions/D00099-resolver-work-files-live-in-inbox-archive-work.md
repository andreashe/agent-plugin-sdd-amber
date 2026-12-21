# D00099 – Resolver work files live in inbox/archive/work

- Status: superseded by D00101
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: resolve-6

## Context
The resolver must hand `audit new` JSON and text files (requirements, readiness, assumptions) and must tell the skill which inbox files are settled. The guard denies agents every write under `.amber/.state/`, and a file in the inbox itself would count as an open inbox item.

## Decision
Work files of the resolver go to `.amber/inbox/archive/work/` (no script or agent reads the archive). The settled inbox files are listed in `resolved-<mode>-<area>.txt` there, one name per line; the skill archives exactly these with `inbox archive`. The resolver's events name `inbox:archive/<date>/<file>` as source and give the file in the inbox with `--source-file`.

## Consequences
Nothing in the inbox is mistaken for pending work; the user may delete the archive at any time.

## Alternatives considered
- Work files in `.amber/.state/` - rejected: policy A denies agents that folder.
- Let the resolver archive the files itself - rejected: the specs give archiving to the skill after validation.
