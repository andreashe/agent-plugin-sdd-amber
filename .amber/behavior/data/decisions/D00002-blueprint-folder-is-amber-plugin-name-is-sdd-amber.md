# D00002 – Blueprint folder is `.amber`, plugin name is `sdd-amber`

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-1, data-F1, integrations-F1

## Context
The blueprint needs one fixed folder name so that skills, hooks, scripts and other tools find it. The plugin needs one name for its commands (`/sdd-amber:<skill>`) and its program. Amber preserves things unchanged through time, as the blueprint preserves the knowledge of a project.

## Decision
The blueprint folder is called `.amber`. The plugin is called `sdd-amber`, and so is its command-line program.

## Consequences
Every path in the documentation and every discovery rule uses `.amber/amber.json`. Renaming either name later would change every project that uses the plugin.

## Alternatives considered
- No alternatives were recorded; both names are a user mandate (section 1.2, section 13.3: folder name and plugin name are unchanged).
