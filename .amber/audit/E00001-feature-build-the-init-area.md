# E00001 – Build the init area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: init
- Rules: init-1, init-2, init-3, init-4, init-5, init-6, init-7, init-8, init-9, init-10, init-11, init-12, init-13, init-14, init-15, init-16, init-17, init-18, init-19, init-20, init-21, init-22, init-23
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the init area of the plugin: the skill `/sdd-amber:init` creates the `.amber/` blueprint of a project from templates, fills the first areas, detects the project's test setup and adds the reference blocks to `CLAUDE.md` and `AGENTS.md`.

## Business reason
A user must be able to start a blueprint with one command, and deterministic creation avoids the mistakes of a model writing files one by one. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00001.R1 | In a project without a blueprint, `/sdd-amber:init` creates `.amber/` with `README.md`, `amber.json`, `.gitignore`, `behavior/overview.md`, the standard areas `data`, `api` and `integrations`, the six layers `design`, `tech`, `copy`, `operations`, `docs` and `linting`, and an `inbox/` that contains only `requests.md`. | see business reason | prompt | init-1 |
| E00001.R2 | A newly created `amber.json` holds format version 1, project version `0.0.0` and the six default layers. | see business reason | prompt | init-2 |
| E00001.R3 | A newly created `requests.md` contains exactly the template text and no example wishes. | see business reason | prompt | init-3 |
| E00001.R4 | A newly created `.amber/README.md` contains the current rulebook and lists the areas and layers that exist. | see business reason | prompt | init-4 |
| E00001.R5 | The skill never creates `.amber/` as a side effect of any other skill; only `init` and `rebuild-config` create one. | see business reason | prompt | init-5 |
| E00001.R6 | The skill never overwrites an existing file in `.amber/`. | see business reason | prompt | init-6 |
| E00001.R7 | For a new project the skill asks for a one-paragraph project description as a plain question, unless the description is given as the skill argument. | see business reason | prompt | init-7 |
| E00001.R8 | For an existing codebase the skill summarizes the repository (languages, size, top-level structure) and reads the root `README.md` instead of asking for a description. | see business reason | prompt | init-8 |
| E00001.R9 | The skill proposes between three and eight initial areas, each with a one-line description and keywords, and creates only the areas the user confirmed. | see business reason | prompt | init-9 |
| E00001.R10 | Each created area has a `spec.md`, a `decisions/` folder with an index, and a row in `behavior/overview.md`. | see business reason | prompt | init-10 |
| E00001.R11 | The skill detects languages, the test command, test paths, JUnit report options and lint tools from project files (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pom.xml`, `build.gradle`, `Makefile`) and shows the result before storing it. | see business reason | prompt | init-11 |
| E00001.R12 | Detection never runs any detected command. | see business reason | prompt | init-12 |
| E00001.R13 | When detection is unsure, the skill asks the user and stores only the confirmed values in `amber.json`. | see business reason | prompt | init-13 |
| E00001.R14 | When the folder structure makes it obvious, the skill proposes source path patterns per area. | see business reason | prompt | init-14 |
| E00001.R15 | Command trust is recorded only after the user has seen and confirmed the commands. | see business reason | prompt | init-15 |
| E00001.R16 | The skill adds one reference block to `CLAUDE.md` that imports the rulebook, and one plain reference block to `AGENTS.md`, creating the files when they do not exist. | see business reason | prompt | init-16 |
| E00001.R17 | Running the skill again leaves exactly one reference block in each file. | see business reason | prompt | init-17 |
| E00001.R18 | When `CLAUDE.md` contains the line `@AGENTS.md`, both files still receive their block, and the block with the import is the one in `CLAUDE.md`. | see business reason | prompt | init-18 |
| E00001.R19 | When one of the two files is a symbolic link to the other, the block is written once, in the `CLAUDE.md` form. | see business reason | prompt | init-19 |
| E00001.R20 | When `.amber/` already exists, the skill overwrites nothing, validates the blueprint, reports what is missing (standard folders, files, reference blocks, `.gitignore`) and offers to add exactly those. | see business reason | prompt | init-20 |
| E00001.R21 | The repair mode adds missing standard files only, including a missing `requests.md`, and never changes an existing file. | see business reason | prompt | init-21 |
| E00001.R22 | Running the skill twice in a row leaves every file unchanged. | see business reason | prompt | init-22 |
| E00001.R23 | At the end the skill tells the user about `/sdd-amber:presets`, about `/sdd-amber:extract` (for existing codebases) and that new wishes go into `.amber/inbox/requests.md` followed by `/sdd-amber:resolve`. | see business reason | prompt | init-23 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| init-1 | In a project without a blueprint, `/sdd-amber:init` creates `.amber/` with `README.md`, `amber.json`, `.gitignore`, `behavior/overview.md`, the standard areas `data`, `api` and `integrations`, the six layers `design`, `tech`, `copy`, `operations`, `docs` and `linting`, and an `inbox/` that contains only `requests.md`. |
| init-2 | A newly created `amber.json` holds format version 1, project version `0.0.0` and the six default layers. |
| init-3 | A newly created `requests.md` contains exactly the template text and no example wishes. |
| init-4 | A newly created `.amber/README.md` contains the current rulebook and lists the areas and layers that exist. |
| init-5 | The skill never creates `.amber/` as a side effect of any other skill; only `init` and `rebuild-config` create one. |
| init-6 | The skill never overwrites an existing file in `.amber/`. |
| init-7 | For a new project the skill asks for a one-paragraph project description as a plain question, unless the description is given as the skill argument. |
| init-8 | For an existing codebase the skill summarizes the repository (languages, size, top-level structure) and reads the root `README.md` instead of asking for a description. |
| init-9 | The skill proposes between three and eight initial areas, each with a one-line description and keywords, and creates only the areas the user confirmed. |
| init-10 | Each created area has a `spec.md`, a `decisions/` folder with an index, and a row in `behavior/overview.md`. |
| init-11 | The skill detects languages, the test command, test paths, JUnit report options and lint tools from project files (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pom.xml`, `build.gradle`, `Makefile`) and shows the result before storing it. |
| init-12 | Detection never runs any detected command. |
| init-13 | When detection is unsure, the skill asks the user and stores only the confirmed values in `amber.json`. |
| init-14 | When the folder structure makes it obvious, the skill proposes source path patterns per area. |
| init-15 | Command trust is recorded only after the user has seen and confirmed the commands. |
| init-16 | The skill adds one reference block to `CLAUDE.md` that imports the rulebook, and one plain reference block to `AGENTS.md`, creating the files when they do not exist. |
| init-17 | Running the skill again leaves exactly one reference block in each file. |
| init-18 | When `CLAUDE.md` contains the line `@AGENTS.md`, both files still receive their block, and the block with the import is the one in `CLAUDE.md`. |
| init-19 | When one of the two files is a symbolic link to the other, the block is written once, in the `CLAUDE.md` form. |
| init-20 | When `.amber/` already exists, the skill overwrites nothing, validates the blueprint, reports what is missing (standard folders, files, reference blocks, `.gitignore`) and offers to add exactly those. |
| init-21 | The repair mode adds missing standard files only, including a missing `requests.md`, and never changes an existing file. |
| init-22 | Running the skill twice in a row leaves every file unchanged. |
| init-23 | At the end the skill tells the user about `/sdd-amber:presets`, about `/sdd-amber:extract` (for existing codebases) and that new wishes go into `.amber/inbox/requests.md` followed by `/sdd-amber:resolve`. |

## Assumptions
None.
