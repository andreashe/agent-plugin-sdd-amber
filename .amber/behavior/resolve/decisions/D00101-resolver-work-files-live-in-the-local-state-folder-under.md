# D00101 – Resolver work files live in the local state folder under work

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: D00099
- Rules: resolve-6

## Context
D00099 put resolver work files into `.amber/inbox/archive/work/`, but spec 3.8 says nothing in `inbox/archive/` is read by any skill, agent or script, and the resolver's work files are read by the CLI and the skill.

## Decision
Work files of the resolver go to `.amber/.state/work/` (local, never committed). The settled inbox files are listed in `.amber/.state/work/resolved-<mode>-<area>.txt`, one name per line; the skill reads these lists and archives exactly these files. The guard lets the main conversation and the resolver write there (D00100). Everything else of D00099 stays: events name `inbox:archive/<date>/<file>` as source and give the inbox file with `--source-file`.

## Consequences
The archive stays unread. Work files are local and may be deleted at any time.

## Alternatives considered
- Keep `inbox/archive/work/` - rejected: contradicts spec 3.8.
- Files in the inbox - rejected: they would count as open inbox items.
