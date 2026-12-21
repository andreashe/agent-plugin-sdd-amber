# E00002 – Build the presets area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: presets
- Rules: presets-1, presets-2, presets-3, presets-4, presets-5, presets-6, presets-7, presets-8, presets-9, presets-10, presets-11, presets-12, presets-13, presets-14, presets-15, presets-16, presets-17, presets-18, presets-19, presets-20, presets-21, presets-22, presets-23, presets-24, presets-25
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the presets area of the plugin: the skill `/sdd-amber:presets` lets a user adopt ready-made practices (a documentation structure, linting rules) for a layer of the blueprint.

## Business reason
Teams and individuals want to share presets without the plugin cloning or fetching anything. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00002.R1 | The list of presets combines three sources in this order: user presets in `~/.amber/presets/`, team presets from the local directories named in `presetSources`, and the presets shipped with the plugin. | see business reason | prompt | presets-1 |
| E00002.R2 | When the same preset name exists in several sources, the first source in that order is used and the others are shown as shadowed. | see business reason | prompt | presets-2 |
| E00002.R3 | The plugin never clones, fetches or downloads a preset. | see business reason | prompt | presets-3 |
| E00002.R4 | The list shows for each preset its name, target layer, description, version, source and whether it is already installed, and can be printed as JSON. | see business reason | prompt | presets-4 |
| E00002.R5 | Variants of a preset are listed under their base preset. | see business reason | prompt | presets-5 |
| E00002.R6 | Preset names given as skill arguments skip the selection question. | see business reason | prompt | presets-6 |
| E00002.R7 | When the target layer is empty, installation writes the preset's rules into the layer, creates a decision record 'Adopted from preset <name> v<version>' with origin user, and records the preset as installed in `amber.json`. | see business reason | prompt | presets-7 |
| E00002.R8 | When the target layer already has content, installation never overwrites or merges it and writes `inbox/preset-<name>-conflict.md` of kind question describing the differences. | see business reason | prompt | presets-8 |
| E00002.R9 | When the same preset in the same version is already installed, installation does nothing. | see business reason | prompt | presets-9 |
| E00002.R10 | When the same preset is installed in a different version, installation is treated like a filled layer and writes a conflict file. | see business reason | prompt | presets-10 |
| E00002.R11 | Installing a variant while its base or another variant is installed follows the rule for a different installed version. | see business reason | prompt | presets-11 |
| E00002.R12 | Running the skill twice with the same selection changes nothing. | see business reason | prompt | presets-12 |
| E00002.R13 | A dry run prints what installation would do and writes nothing. | see business reason | prompt | presets-13 |
| E00002.R14 | Setup steps and file copies never run without the user's confirmation, and the user sees the exact commands and target paths first. | see business reason | prompt | presets-14 |
| E00002.R15 | Setup commands are stored as argument lists, never as shell strings. | see business reason | prompt | presets-15 |
| E00002.R16 | A preset never overwrites an existing project file; a conflicting file is reported and skipped. | see business reason | prompt | presets-16 |
| E00002.R17 | Settings a preset adds to `amber.json` replace only top-level keys, and existing values are shown to the user before they are replaced. | see business reason | prompt | presets-17 |
| E00002.R18 | When a preset's setup depends on the project language, the steps are chosen by the detected language. | see business reason | prompt | presets-18 |
| E00002.R19 | A preset without the required fields `name`, `layer`, `version` (semantic version) and `description` is rejected with a message naming the missing field. | see business reason | prompt | presets-19 |
| E00002.R20 | The skill can be run at any time, not only directly after `init`. | see business reason | prompt | presets-20 |
| E00002.R21 | The plugin ships the presets `docs-split` for the layer `docs` and `linting` for the layer `linting`. | see business reason | prompt | presets-21 |
| E00002.R22 | Installing `linting` enables lint on edit, stores lint rules and a project-wide lint command in `amber.json`, and records command trust only after the user confirmed the commands. | see business reason | prompt | presets-22 |
| E00002.R23 | When no supported language is detected, installing `linting` still installs the rules, states 'none chosen yet' for the tools and writes an inbox question. | see business reason | prompt | presets-23 |
| E00002.R24 | Linting tools are installed as project dev dependencies of the language's package manager, never globally. | see business reason | prompt | presets-24 |
| E00002.R25 | Heavy analysis tools are not run on every edit; their findings may be put into the inbox. | see business reason | prompt | presets-25 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| presets-1 | The list of presets combines three sources in this order: user presets in `~/.amber/presets/`, team presets from the local directories named in `presetSources`, and the presets shipped with the plugin. |
| presets-2 | When the same preset name exists in several sources, the first source in that order is used and the others are shown as shadowed. |
| presets-3 | The plugin never clones, fetches or downloads a preset. |
| presets-4 | The list shows for each preset its name, target layer, description, version, source and whether it is already installed, and can be printed as JSON. |
| presets-5 | Variants of a preset are listed under their base preset. |
| presets-6 | Preset names given as skill arguments skip the selection question. |
| presets-7 | When the target layer is empty, installation writes the preset's rules into the layer, creates a decision record 'Adopted from preset <name> v<version>' with origin user, and records the preset as installed in `amber.json`. |
| presets-8 | When the target layer already has content, installation never overwrites or merges it and writes `inbox/preset-<name>-conflict.md` of kind question describing the differences. |
| presets-9 | When the same preset in the same version is already installed, installation does nothing. |
| presets-10 | When the same preset is installed in a different version, installation is treated like a filled layer and writes a conflict file. |
| presets-11 | Installing a variant while its base or another variant is installed follows the rule for a different installed version. |
| presets-12 | Running the skill twice with the same selection changes nothing. |
| presets-13 | A dry run prints what installation would do and writes nothing. |
| presets-14 | Setup steps and file copies never run without the user's confirmation, and the user sees the exact commands and target paths first. |
| presets-15 | Setup commands are stored as argument lists, never as shell strings. |
| presets-16 | A preset never overwrites an existing project file; a conflicting file is reported and skipped. |
| presets-17 | Settings a preset adds to `amber.json` replace only top-level keys, and existing values are shown to the user before they are replaced. |
| presets-18 | When a preset's setup depends on the project language, the steps are chosen by the detected language. |
| presets-19 | A preset without the required fields `name`, `layer`, `version` (semantic version) and `description` is rejected with a message naming the missing field. |
| presets-20 | The skill can be run at any time, not only directly after `init`. |
| presets-21 | The plugin ships the presets `docs-split` for the layer `docs` and `linting` for the layer `linting`. |
| presets-22 | Installing `linting` enables lint on edit, stores lint rules and a project-wide lint command in `amber.json`, and records command trust only after the user confirmed the commands. |
| presets-23 | When no supported language is detected, installing `linting` still installs the rules, states 'none chosen yet' for the tools and writes an inbox question. |
| presets-24 | Linting tools are installed as project dev dependencies of the language's package manager, never globally. |
| presets-25 | Heavy analysis tools are not run on every edit; their findings may be put into the inbox. |

## Assumptions
None.
