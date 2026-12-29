# Init

<!-- amber:area id=init -->

## Purpose
The skill `/sdd-amber:init` creates the `.amber/` blueprint of a project from templates, fills the first areas, detects the project's test setup and adds the reference blocks to `CLAUDE.md` and `AGENTS.md`. It serves anyone who starts using sdd-amber, in a new or an existing project. Running it twice changes nothing.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| init-1 | In a project without a blueprint, `/sdd-amber:init` creates `.amber/` with `README.md`, `amber.json`, `.gitignore`, `behavior/overview.md`, the standard areas `data`, `api` and `integrations`, the six layers `design`, `tech`, `copy`, `operations`, `docs` and `linting`, and an `inbox/` that contains only `requests.md`. | implemented | 0.1.0 | test | — |
| init-2 | A newly created `amber.json` holds format version 1, project version `0.0.0` and the six default layers. | implemented | 0.1.0 | test | — |
| init-3 | A newly created `requests.md` contains exactly the template text and no example wishes. | implemented | 0.1.0 | test | — |
| init-4 | A newly created `.amber/README.md` contains the current rulebook and lists the areas and layers that exist. | implemented | 0.1.0 | test | — |
| init-5 | ~~The skill never creates `.amber/` as a side effect of any other skill; only `init` and `rebuild-config` create one.~~ | removed | 0.1.0 | test | D00121 |
| init-6 | The skill never overwrites an existing file in `.amber/`. | implemented | 0.1.0 | test | — |
| init-7 | ~~For a new project the skill asks for a one-paragraph project description as a plain question, unless the description is given as the skill argument.~~ | removed | — | test | D00108 |
| init-8 | ~~For an existing codebase the skill summarizes the repository (languages, size, top-level structure) and reads the root `README.md` instead of asking for a description.~~ | removed | — | test | D00108 |
| init-9 | ~~The skill proposes between three and eight initial areas, each with a one-line description and keywords, and creates only the areas the user confirmed.~~ | removed | — | test | D00108 |
| init-10 | Each created area has a `spec.md`, a `decisions/` folder with an index, and a row in `behavior/overview.md`. | implemented | 0.1.0 | test | — |
| init-11 | The skill detects languages, the test command, test paths, JUnit report options and lint tools from project files (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pom.xml`, `build.gradle`, `Makefile`) and shows the result before storing it. | implemented | 0.1.0 | test | — |
| init-12 | Detection never runs any detected command. | implemented | 0.1.0 | test | — |
| init-13 | ~~When detection is unsure, the skill asks the user and stores only the confirmed values in `amber.json`.~~ | removed | — | test | D00108 |
| init-14 | When the folder structure makes it obvious, the skill proposes source path patterns per area. | implemented | 0.1.0 | test | — |
| init-15 | ~~Command trust is recorded only after the user has seen and confirmed the commands.~~ | removed | — | test | D00108 |
| init-16 | The skill adds one reference block to `CLAUDE.md` that imports the rulebook, and one plain reference block to `AGENTS.md`, creating the files when they do not exist. | implemented | 0.1.0 | test | — |
| init-17 | Running the skill again leaves exactly one reference block in each file. | implemented | 0.1.0 | test | — |
| init-18 | When `CLAUDE.md` contains the line `@AGENTS.md`, both files still receive their block, and the block with the import is the one in `CLAUDE.md`. | implemented | 0.1.0 | test | — |
| init-19 | When one of the two files is a symbolic link to the other, the block is written once, in the `CLAUDE.md` form. | implemented | 0.1.0 | test | — |
| init-20 | When `.amber/` already exists, the skill overwrites nothing, validates the blueprint, reports what is missing (standard folders, files, reference blocks, `.gitignore`) and adds exactly those without asking. | implemented | 0.1.0 | test | — |
| init-21 | The repair mode adds missing standard files only, including a missing `requests.md`, and never changes an existing file. | implemented | 0.1.0 | test | — |
| init-22 | Running the skill twice in a row leaves every file unchanged. | implemented | 0.1.0 | test | — |
| init-23 | At the end the skill tells the user about `/sdd-amber:presets`, about `/sdd-amber:extract` (for existing codebases) and that new wishes go into `.amber/inbox/requests.md` followed by `/sdd-amber:resolve`. | implemented | unreleased | review | — |
| init-24 | The skill needs no argument and asks the user nothing: it creates the standard files and reference blocks and ends with a summary. | implemented | 0.1.0 | test | D00108 |
| init-25 | ~~When project files show a test command, the skill stores it with the test paths in `amber.json` and records command trust for it without asking, and names both in the summary.~~ | removed | 0.1.0 | test | D00138 |
| init-26 | `init` also creates the folder `.amber/rebuild/import/` with a short page that says which files belong there and what to do next; when an export already lies there, the summary names `/sdd-amber:rebuild-import` as the next step. | implemented | 0.1.0 | test | D00121 |
| init-27 | Only `init` creates `.amber/`; no other skill creates one as a side effect. | implemented | 0.1.0 | test | D00121 |
| init-28 | When project files show a test command, the skill stores it with the test paths in `amber.json` without asking, and names both in the summary. | implemented | 0.2.0 | test | D00138 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| init-F1 | The skill is named `init`, is started as `/sdd-amber:init`, can be started only by the user (not by the model), and accepts the optional argument `[project description]`. | implemented | unreleased | test | build-instructions-v2.md section 5.0 and 5.1 |
| init-F2 | The block in `CLAUDE.md` is exactly: `<!-- sdd-amber -->`, then the line `This project uses sdd-amber. Before changing behavior, follow the rules in @.amber/README.md`, then `<!-- /sdd-amber -->`. | implemented | unreleased | test | build-instructions-v2.md section 3.10 |
| init-F3 | The block in `AGENTS.md` is exactly: `<!-- sdd-amber -->`, then the line `This project uses sdd-amber. Before changing behavior, read `.amber/README.md` and follow it.`, then `<!-- /sdd-amber -->`. | implemented | unreleased | test | build-instructions-v2.md section 3.10 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| init-1, init-2, init-3, init-4, init-5, init-6 | A user must be able to start a blueprint with one command, and deterministic creation avoids the mistakes of a model writing files one by one. | stated | D00012 |
| init-7, init-8, init-9, init-10 | The input differs: a new project can only be described by its owner, an existing one can be read. | derived | D00012 |
| init-11, init-12, init-13, init-14, init-15 | Test commands, test paths and report settings differ per language, and wrong guesses would later break rule promotion and rebuilds; the user must see what is stored. | derived | D00016 |
| init-16, init-17, init-18, init-19 | A pointer the model has to follow voluntarily is the instruction most likely to be skipped, so the rulebook is imported into every session. | stated | D00012 |
| init-20, init-21, init-22 | Adopting the tool in a project that already has a blueprint must be safe and repeatable (idempotency, safety requirements). | derived | D00012 |
| init-23 | The user should always know where new wishes go and what to do next, without guessing. | stated | D00010 |
| init-F1, init-F2, init-F3 | The skill name, who may start it, and the exact reference blocks are user mandates. | stated | D00012 |
| init-24, init-25 | Starting must be possible before anything is known about the project; details come from wishes and `resolve`. | stated | D00108 |
| init-26, init-27 | The place for a rebuild import must exist and explain itself before the user needs it. | stated | D00121 |
| init-28 | Only trusted code owners change the settings, so a second confirmation of a reviewed change adds work without protection. | stated | D00138 |

## Out of scope
Choosing presets (see `presets`), recovering rules from code (see `extract`), and editing existing project files other than `CLAUDE.md` and `AGENTS.md`.

## Open points
None.
