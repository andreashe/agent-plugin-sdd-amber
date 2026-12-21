# D00058 – Documentation and linting layers follow the built-in presets

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: docs-1, docs-2, docs-3, presets-F2, linting-1, linting-2, linting-3, linting-4, linting-5

## Context
Bootstrap step 1 says the layers `docs` and `linting` of the plugin's own blueprint are filled from the two built-in presets. The plugin's documentation also needs a third folder for control by other systems.

## Decision
`layers/docs` and `layers/linting` are written by hand from the content of the presets `docs-split` and `linting`, adapted to this repository: `docs/integration/` is added as a third documentation folder, and the current tools are the Python tools of this project. The `installedPresets` entry stays empty because no preset was installed by the CLI.

## Consequences
When the CLI exists, `presets install` finds both layers filled and would write conflict files; the layers are therefore maintained by hand.

## Alternatives considered
- Install the presets with the CLI – impossible in bootstrap step 1 because no CLI exists.
