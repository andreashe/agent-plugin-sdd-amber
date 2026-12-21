# D00023 – Team presets come from local directories; the plugin never clones

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: presets-4

## Context
Teams want to share presets, but cloning or fetching conflicts with the rule that the plugin never performs git write operations and uses no network.

## Decision
Team presets come from local directories listed in `amber.json` → `presetSources` (for example a checkout the user keeps up to date). User presets live in `~/.amber/presets/`, built-in presets in the plugin. The plugin never clones or fetches anything.

## Consequences
If the same preset name exists in several sources, the first source in the order user, team, built-in wins and the others are shown as shadowed.

## Alternatives considered
- Clone a team repository into a cache – rejected: network access and git operations by the plugin, and a cache to manage (section 13.2).
