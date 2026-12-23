# Rebuild export and import

<!-- amber:area id=rebuild-config -->

## Purpose
Carries a blueprint from the old project into a new one and prepares the rebuild there. `/sdd-amber:rebuild-export` collects everything in one folder of the old project; the user copies it into the import folder of the new project, where `/sdd-amber:rebuild-import` asks what should change and prepares the rebuild. It serves the user who wants the software rebuilt, with the same or with other technology.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| rebuild-config-1 | ~~The skill stops when validation reports errors.~~ | removed | unreleased | test | D00121 |
| rebuild-config-2 | ~~The skill stops when the inbox is not empty and recommends `/sdd-amber:resolve`.~~ | removed | unreleased | test | D00121 |
| rebuild-config-3 | ~~The user can explicitly choose to continue with a non-empty inbox; this is recorded as `inbox-override: yes` and the open items are listed in the rebuild report.~~ | removed | unreleased | test | D00121 |
| rebuild-config-4 | ~~The skill shows from the status the rules without a test and the rules verified by review only, and explains that such behavior cannot be verified mechanically; this is informational.~~ | removed | unreleased | test | D00121 |
| rebuild-config-5 | ~~The skill asks for each layer whether it is kept or set free.~~ | removed | — | test | D00121 |
| rebuild-config-6 | ~~The skill lists all rules and decisions with status shortcut in areas and in layers set to keep, and offers to keep all as they are or to stop so the user can write the desired behavior into the inbox.~~ | removed | unreleased | test | D00121 |
| rebuild-config-7 | ~~The skill asks for the model per phase (architect, judge, tests, implement, verify, review) and offers the aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit`.~~ | removed | — | test | D00121 |
| rebuild-config-8 | ~~The skill asks whether the old code may be used as reference only (default) or not at all; it can never be used as a template.~~ | removed | unreleased | test | D00121 |
| rebuild-config-9 | ~~The skill proposes a build order of the areas based on dependencies and leaves out areas whose spec is 'Not applicable' and has no rules; the user can change the order.~~ | removed | unreleased | test | D00121 |
| rebuild-config-10 | ~~The skill asks whether to pause after the architecture step and whether to run a review at the end.~~ | removed | — | test | D00121 |
| rebuild-config-11 | ~~The rebuild target must not exist or must be empty, must not contain the source project, and the old code is never overwritten in place.~~ | removed | unreleased | test | D00121 |
| rebuild-config-12 | The configuration file `rebuild.md` has the headings Layers, Models, Options and Build order with `key: value` lines and a numbered build order, and an unknown key is an error. | implemented | unreleased | test | — |
| rebuild-config-13 | ~~The command line can print `rebuild.md` as JSON and write it from a JSON document after running the same preconditions as the skill.~~ | removed | unreleased | test | D00121 |
| rebuild-config-14 | ~~Creating the target copies `.amber/` without the inbox contents, without `.state/` and without runtime files of an earlier rebuild, and gives the target a fresh `requests.md`.~~ | removed | unreleased | test | D00121 |
| rebuild-config-15 | ~~The target receives a copy of `audit/` and of `CHANGELOG.md` when it exists, and the reference blocks in `CLAUDE.md` and `AGENTS.md`.~~ | removed | unreleased | test | D00121 |
| rebuild-config-16 | ~~In the target every implemented and shortcut rule becomes planned with `Since` reset to `—`, and the original status and `Since` are remembered so both are restored when the rule's test passes.~~ | removed | unreleased | test | D00121 |
| rebuild-config-17 | ~~When the technology layer is free, the target's technology-specific settings (area paths, test paths, test command, test report, lint rules, project-wide lint command, golden command, API export command) are cleared and lint on edit is switched off.~~ | removed | unreleased | test | D00121 |
| rebuild-config-18 | ~~The target receives no source code, no tests and no documentation.~~ | removed | unreleased | test | D00121 |
| rebuild-config-19 | ~~The skill ends by telling the user exactly how to start the rebuild: enable the plugin for the target, open a new session in the target (with the source added when old code may be referenced), use a permission mode that accepts file edits, and run `/sdd-amber:rebuild`.~~ | removed | unreleased | test | D00121 |
| rebuild-config-20 | The export writes one folder, `.amber/rebuild/export/`, with everything the new project needs: the blueprint with its decisions, audit trail, attachments and golden cases, the changelog, the open inbox items, a description of the source project and a start page with the next steps. | implemented | unreleased | test | D00121 |
| rebuild-config-21 | The export contains no source code, no tests, no documentation, no local state and no files of an earlier rebuild. | implemented | unreleased | test | D00121 |
| rebuild-config-22 | The export refreshes the generated indexes first; when validation still reports errors, or a run is active, it lists the reasons, writes nothing and leaves an earlier export untouched. | implemented | unreleased | test | D00121 |
| rebuild-config-23 | The export skill repairs format damage that does not change any meaning (for example a stray character before a title) without asking and names each repair; it asks the user only when the fix needs a decision about content. | implemented | unreleased | test | D00121 |
| rebuild-config-24 | Open inbox items never stop an export: they are exported and named, the import puts them into the inbox of the new project without overwriting a file there, and the rebuild report lists them. | implemented | unreleased | test | D00121 |
| rebuild-config-25 | A repeated export replaces the earlier export completely. | implemented | unreleased | test | D00121 |
| rebuild-config-26 | The export describes the detected aspects of the source with their current value where it is known: programming language, framework, and every layer besides technology that has a rule or a decision. | implemented | unreleased | test | D00121 |
| rebuild-config-27 | The export asks no question and reports, for information only, the rules without a test, the rules verified by review only, and the shortcuts. | implemented | unreleased | test | D00121 |
| rebuild-config-28 | The import takes the export from `.amber/rebuild/import/`, either directly in that folder or in one folder inside it; when there is no export, or more than one, it changes nothing in the blueprint and says what to copy where. | implemented | unreleased | test | D00121 |
| rebuild-config-29 | The import skill asks one thing: rebuild with everything as it was, or choose from the list of detected aspects what to change, with an optional wish for each chosen aspect; after that it prepares the project without another question. | implemented | unreleased | test | D00124 |
| rebuild-config-30 | A layer is set free when one of its aspects is to change and is kept otherwise; changing the programming language or the framework frees the technology layer, and the one of the two that was not chosen is recorded as to be kept. | implemented | unreleased | test | D00124 |
| rebuild-config-31 | The choices and wishes are written to `.amber/rebuild/import/choices.md`, which the user may edit before the rebuild starts. | implemented | unreleased | test | D00124 |
| rebuild-config-32 | The import fills a project whose blueprint has no rule, no decision and no audit event at once; in any other project it changes nothing unless replacing is chosen explicitly, and then it first makes a backup of the blueprint and names its place. | implemented | unreleased | test | D00121 |
| rebuild-config-33 | The import prepares and validates everything aside first, so an import that fails leaves the project unchanged. | implemented | unreleased | test | D00121 |
| rebuild-config-34 | In the imported blueprint every implemented and shortcut rule becomes planned with `Since` reset to `—`, and the original status and `Since` are remembered so both are restored when the tests of the rule pass. | implemented | unreleased | test | D00121, D00077 |
| rebuild-config-35 | When the technology layer is free, the technology-specific settings (area paths, test paths, test command, test report, lint rules, project-wide lint command, golden command, API export command) are cleared and lint on edit is switched off. | implemented | unreleased | test | D00121 |
| rebuild-config-36 | ~~Everything the user was not asked gets a default that is shown in the summary and can be changed in `.amber/rebuild.md` before the start: models from the project settings, old code not used, shortcuts kept, build order from the proposal, a review at the end, and a pause after the architecture only when the technology layer is free.~~ | removed | unreleased | test | D00124 |
| rebuild-config-37 | The proposed build order puts `data` first and `api` and `integrations` last and leaves out areas whose spec is 'Not applicable' and has no rules. | implemented | unreleased | test | — |
| rebuild-config-38 | The old code is used only when the user asks for it and the source project can be reached, and then as reference only, never as a template. | implemented | unreleased | test | D00124 |
| rebuild-config-39 | The import refuses to run in the source project itself and while the project has a rebuild that is not archived. | implemented | unreleased | test | D00121 |
| rebuild-config-40 | An export in an older blueprint format is migrated during the import, and an export in a newer format is refused with the advice to update the plugin. | implemented | unreleased | test | D00121 |
| rebuild-config-41 | The import ends by telling the user that further material may be added to `.amber/rebuild/import/`, that wishes about behavior belong in `.amber/inbox/requests.md`, and that `/sdd-amber:rebuild` in the same project is the next step. | implemented | unreleased | test | D00121 |
| rebuild-config-42 | The command line prints `rebuild.md` as JSON. | implemented | unreleased | test | — |
| rebuild-config-43 | Everything the user was not asked gets a default that is shown in the summary and can be changed in `.amber/rebuild.md` before the start: models from the project settings, old code not used, shortcuts kept, build order from the proposal, a review at the end, and no pause after the architecture, also when the technology changes. | implemented | unreleased | test | D00124 |
| rebuild-config-44 | The import leaves the changelog of the source in the import folder and does not place it in the project root. | implemented | unreleased | test | D00124 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| rebuild-config-F1 | ~~The skill is named `rebuild-config`, is started as `/sdd-amber:rebuild-config`, can be started only by the user, and takes no argument.~~ | removed | — | test | build-instructions-v2.md section 5.0 and 5.9 |
| rebuild-config-F2 | A rebuild runs in its own session inside a new target directory, never in the source project. | planned | — | test | build-instructions-v2.md section 5.9 |
| rebuild-config-F3 | The two steps are the skills `rebuild-export`, started in the old project as `/sdd-amber:rebuild-export`, and `rebuild-import`, started in the new project after `init` as `/sdd-amber:rebuild-import`; both can be started only by the user. | implemented | unreleased | test | user request 2026-12-22 |
| rebuild-config-F4 | The user never has to copy anything by hand other than the content of the export folder into the import folder. | implemented | unreleased | test | user request 2026-12-22 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| rebuild-config-1, rebuild-config-2, rebuild-config-3, rebuild-config-4 | A rebuild freezes the blueprint, so it must start only from a consistent, resolved blueprint. | stated | D00010 |
| rebuild-config-5, rebuild-config-6, rebuild-config-7, rebuild-config-8, rebuild-config-9, rebuild-config-10 | The user decides per layer and per shortcut what a rebuild may change. | stated | D00006 |
| rebuild-config-11, rebuild-config-12, rebuild-config-13, rebuild-config-14, rebuild-config-15, rebuild-config-16, rebuild-config-17, rebuild-config-18, rebuild-config-19 | The rebuild must run inside its own project so that all writes stay inside it. | stated | D00026 |
| rebuild-config-F1, rebuild-config-F2 | Skill name and the rule about a separate session are user mandates. | stated | D00026 |
| rebuild-config-20, rebuild-config-21, rebuild-config-24, rebuild-config-25, rebuild-config-26, rebuild-config-28, rebuild-config-41, rebuild-config-F3, rebuild-config-F4 | The earlier way over a configuration and a scaffolded directory was hard to follow: the user did not know which project to work in and had to copy files by hand. | stated | D00121 |
| rebuild-config-22, rebuild-config-23, rebuild-config-27, rebuild-config-37, rebuild-config-42 | A rebuild needs a consistent blueprint, but a formal defect must not send the user on a repair tour. | derived | D00121 |
| rebuild-config-29, rebuild-config-30, rebuild-config-31, rebuild-config-36, rebuild-config-38 | The user wants to say only what should be different and have the rest prepared without further interaction. | stated | D00122 |
| rebuild-config-32, rebuild-config-33, rebuild-config-34, rebuild-config-35, rebuild-config-39, rebuild-config-40 | The user feared that work already done in the new project would be overwritten. | derived | D00121 |
| rebuild-config-43 | The user expects a started rebuild to create the software; a run that stopped after the design looked broken. | stated | D00124 |
| rebuild-config-44 | A changelog in a project without software was mistaken for the result of the rebuild. | stated | D00124 |

## Out of scope
Running the rebuild itself (see `rebuild`), transporting the export folder to the new project, and copying source code, tests or documentation.

## Open points
None.
