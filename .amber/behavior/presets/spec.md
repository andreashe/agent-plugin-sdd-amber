# Presets

<!-- amber:area id=presets -->

## Purpose
The skill `/sdd-amber:presets` lets a user adopt ready-made practices (a documentation structure, linting rules) for a layer of the blueprint. It covers listing from three sources, installation into an empty layer, conflict handling and the two built-in presets `docs-split` and `linting`.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| presets-1 | The list of presets combines three sources in this order: user presets in `~/.amber/presets/`, team presets from the local directories named in `presetSources`, and the presets shipped with the plugin. | implemented | 0.1.0 | test | — |
| presets-2 | When the same preset name exists in several sources, the first source in that order is used and the others are shown as shadowed. | implemented | 0.1.0 | test | — |
| presets-3 | The plugin never clones, fetches or downloads a preset. | implemented | 0.1.0 | test | — |
| presets-4 | The list shows for each preset its name, target layer, description, version, source and whether it is already installed, and can be printed as JSON. | implemented | 0.1.0 | test | D00023 |
| presets-5 | Variants of a preset are listed under their base preset. | implemented | 0.1.0 | test | — |
| presets-6 | Preset names given as skill arguments skip the selection question. | implemented | unreleased | review | — |
| presets-7 | When the target layer is empty, installation writes the preset's rules into the layer, creates a decision record 'Adopted from preset <name> v<version>' with origin user, and records the preset as installed in `amber.json`. | implemented | 0.1.0 | test | D00024 |
| presets-8 | When the target layer already has content, installation never overwrites or merges it and writes `inbox/preset-<name>-conflict.md` of kind question describing the differences. | implemented | 0.1.0 | test | D00024 |
| presets-9 | When the same preset in the same version is already installed, installation does nothing. | implemented | 0.1.0 | test | — |
| presets-10 | When the same preset is installed in a different version, installation is treated like a filled layer and writes a conflict file. | implemented | 0.1.0 | test | D00024 |
| presets-11 | Installing a variant while its base or another variant is installed follows the rule for a different installed version. | implemented | 0.1.0 | test | — |
| presets-12 | Running the skill twice with the same selection changes nothing. | implemented | 0.1.0 | test | — |
| presets-13 | A dry run prints what installation would do and writes nothing. | implemented | 0.1.0 | test | — |
| presets-14 | Setup steps and file copies never run without the user's confirmation, and the user sees the exact commands and target paths first. | implemented | 0.1.0 | test | — |
| presets-15 | Setup commands are stored as argument lists, never as shell strings. | implemented | 0.1.0 | test | — |
| presets-16 | A preset never overwrites an existing project file; a conflicting file is reported and skipped. | implemented | 0.1.0 | test | — |
| presets-17 | Settings a preset adds to `amber.json` replace only top-level keys, and existing values are shown to the user before they are replaced. | implemented | 0.1.0 | test | — |
| presets-18 | When a preset's setup depends on the project language, the steps are chosen by the detected language. | implemented | 0.1.0 | test | — |
| presets-19 | A preset without the required fields `name`, `layer`, `version` (semantic version) and `description` is rejected with a message naming the missing field. | implemented | 0.1.0 | test | — |
| presets-20 | The skill can be run at any time, not only directly after `init`. | implemented | 0.1.0 | test | — |
| presets-21 | The plugin ships the presets `docs-split` for the layer `docs` and `linting` for the layer `linting`. | implemented | 0.1.0 | test | — |
| presets-22 | ~~Installing `linting` enables lint on edit, stores lint rules and a project-wide lint command in `amber.json`, and records command trust only after the user confirmed the commands.~~ | removed | 0.1.0 | test | D00118 |
| presets-23 | ~~When no supported language is detected, installing `linting` still installs the rules, states 'none chosen yet' for the tools and writes an inbox question.~~ | removed | 0.1.0 | test | D00109 |
| presets-24 | Linting tools are installed as project dev dependencies of the language's package manager, never globally. | implemented | 0.1.0 | test | — |
| presets-25 | Heavy analysis tools are not run on every edit; their findings may be put into the inbox. | implemented | unreleased | review | — |
| presets-26 | When no supported language is known, installing `linting` installs the rules, states "none chosen yet" for the tools and writes no question; installing it again once a language is known (project files or the technology layer) fills in the tools. | implemented | 0.1.0 | test | D00109 |
| presets-27 | ~~Installing `linting` stores lint rules and a project-wide lint command in `amber.json` and records command trust only after the user confirmed the commands; lint on edit is switched on at once only when the setup ran, otherwise it waits with the setup until the setup ran.~~ | removed | 0.1.0 | test | D00138 |
| presets-28 | When an implement run starts, every installed language preset whose tools were never chosen gets the tools of the known language, also when its tools section holds other text, without a question. | implemented | 0.1.0 | test | D00118 |
| presets-29 | Installing `linting` stores lint rules and a project-wide lint command in `amber.json`; lint on edit is switched on at once only when the setup ran, otherwise it waits with the setup until the setup ran. | implemented | 0.2.0 | test | D00138 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| presets-F1 | The skill is named `presets`, is started as `/sdd-amber:presets`, can be started only by the user, and accepts the optional argument `[preset-name …]`. | implemented | unreleased | test | build-instructions-v2.md section 5.0 and 5.2 |
| presets-F2 | The built-in presets are named `docs-split` (layer `docs`) and `linting` (layer `linting`). | implemented | unreleased | test | build-instructions-v2.md section 5.2 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| presets-1, presets-2, presets-3, presets-4, presets-5, presets-6 | Teams and individuals want to share presets without the plugin cloning or fetching anything. | stated | D00023 |
| presets-7, presets-8, presets-9, presets-10, presets-11, presets-12, presets-13 | Installing a preset must never destroy what a project has already written down. | stated | D00024 |
| presets-14, presets-15, presets-16, presets-17, presets-18, presets-19, presets-20 | Setup steps run commands and copy files into the user's project, so the user must see and approve exactly what happens. | derived | D00016 |
| presets-21, presets-22, presets-23, presets-24, presets-25 | Standard documentation structure and consistent code quality are wanted in every project, with one place describing them. | stated | D00058 |
| presets-F1, presets-F2 | Skill name, access and the built-in preset names are user mandates. | stated | D00058 |
| presets-26 | Tools follow the language, which often is not known at the start; waiting needs no question. | stated | D00109 |
| presets-27, presets-28 | Lint on edit must not fail for a tool that is not installed yet, and a language chosen late must still get its tools. | stated | D00118 |
| presets-29 | Only trusted code owners change the settings, so a second confirmation of a reviewed change adds work without protection. | stated | D00138 |

## Out of scope
Cloning or updating team preset repositories, merging a preset into a filled layer, and writing the documentation itself.

## Open points
None.
