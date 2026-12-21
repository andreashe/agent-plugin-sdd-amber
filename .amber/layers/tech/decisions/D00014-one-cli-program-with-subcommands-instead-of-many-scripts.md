# D00014 – One CLI program with subcommands instead of many scripts

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: tech-3, tech-4, tech-F2, api-1, api-F1, api-F4, linting-7

## Context
Many separate scripts mean many permission rules, many parsers of the same files and many places for cross-platform handling. The plugin root path also changes with every plugin update.

## Decision
All plugin logic is one command-line program `sdd-amber <subcommand>`, started through a launcher in the plugin's `bin/` directory, which Claude Code puts on the Bash tool's `PATH`. Skills call the bare command; hooks call the absolute launcher path.

## Consequences
One permission rule `Bash(sdd-amber *)` covers everything and stays valid across updates. One parser reads the blueprint. Revision 1's script names became subcommands.

## Alternatives considered
- Call `${CLAUDE_PLUGIN_ROOT}/scripts/...` directly – rejected: the path changes with every update, so stored permission rules would break (section 13.2).
