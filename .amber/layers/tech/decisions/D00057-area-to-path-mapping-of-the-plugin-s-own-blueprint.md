# D00057 – Area-to-path mapping of the plugin's own blueprint

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: tech-6

## Context
The Stop hook and `status` map edited files to areas through `areaPaths`. The plugin's own blueprint has one area per skill plus cross-cutting areas, so the code layout must follow a fixed mapping that later build blocks can rely on.

## Decision
`amber.json` maps each area to its implementation: skill areas to `skills/<name>/**` and their command-line module `scripts/sdd_amber/<module>/**`; `hooks` to `scripts/sdd_amber/hooks/**`, `hooks/**` and `bin/**`; `data` to `scripts/sdd_amber/blueprint/**` and `templates/blueprint/**`; `api` to `scripts/sdd_amber/cli/**`, `scripts/sdd_amber/machine/**` and `templates/schemas/**`; `integrations` to `scripts/sdd_amber/platform/**` and `.claude-plugin/**`. Agents are mapped to the area of the skill that uses them.

## Consequences
Later blocks put code into exactly these module folders. Shared code without an area (for example the run engine's progress writer) lives in `scripts/sdd_amber/runs/**`, mapped to `rebuild`.

## Alternatives considered
- Rely on the folder-name fallback only – rejected: skill names and module names differ.
