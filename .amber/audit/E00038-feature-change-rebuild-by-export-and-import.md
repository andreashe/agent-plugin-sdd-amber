# E00038 – Rebuild by export and import

- Kind: feature-change
- Date: 2026-12-22
- Source: prompt
- Areas: rebuild-config, api, init, rebuild
- Rules: rebuild-config-20, rebuild-config-21, rebuild-config-25, api-F9, rebuild-config-22, rebuild-config-23, rebuild-config-24, rebuild-config-27, rebuild-config-37, init-26, init-27, rebuild-config-26, rebuild-config-28, rebuild-config-29, rebuild-config-30, rebuild-config-31, rebuild-config-36, rebuild-config-38, rebuild-config-34, rebuild-config-35, rebuild-config-42, rebuild-config-32, rebuild-config-33, rebuild-config-39, rebuild-config-40, rebuild-config-41, rebuild-49, rebuild-50, rebuild-51, api-68, rebuild-config-F3, rebuild-config-F4
- Decisions: D00121, D00122
- Comparison: —
- Relates to: E00009, E00010, E00025

## Summary
Replaces the interactive configuration of a rebuild by an export folder in the old project and an import with a single choice in the new one.

## Business reason
The former way was hard to follow and needed files copied by hand. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00038.R1 | A command in the old project gathers all rebuild inputs in one place that can be handed over as a whole. | see business reason | prompt | rebuild-config-20, rebuild-config-21, rebuild-config-25, api-F9 |
| E00038.R2 | Purely formal defects and undecided wishes do not keep a user from handing over a project. | see business reason | prompt | rebuild-config-22, rebuild-config-23, rebuild-config-24, rebuild-config-27, rebuild-config-37 |
| E00038.R3 | Setting up a new project provides an explained drop-off place for the handed-over inputs. | see business reason | prompt | init-26, init-27 |
| E00038.R4 | The new project recognises what was handed over and lists the technologies and layers it finds. | see business reason | prompt | rebuild-config-26, rebuild-config-28 |
| E00038.R5 | The user decides once between an identical setup and selected changes; preparation then finishes unattended. | see business reason | prompt | rebuild-config-29, rebuild-config-30, rebuild-config-31, rebuild-config-36, rebuild-config-38, rebuild-config-34, rebuild-config-35, rebuild-config-42 |
| E00038.R6 | Earlier work in the receiving project survives, by refusal or by a backup. | see business reason | prompt | rebuild-config-32, rebuild-config-33, rebuild-config-39, rebuild-config-40 |
| E00038.R7 | Additional material can be supplied until the rebuild starts and is taken into account by it. | see business reason | prompt | rebuild-config-41, rebuild-49, rebuild-50 |
| E00038.R8 | Every message names the next step and the project in which it happens. | see business reason | prompt | rebuild-51, api-68 |
| E00038.R9 | Handing over the one folder is the only manual file transfer. | see business reason | prompt | rebuild-config-F3, rebuild-config-F4 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| rebuild-config-20 | The export writes one folder, `.amber/rebuild/export/`, with everything the new project needs: the blueprint with its decisions, audit trail, attachments and golden cases, the changelog, the open inbox items, a description of the source project and a start page with the next steps. |
| rebuild-config-21 | The export contains no source code, no tests, no documentation, no local state and no files of an earlier rebuild. |
| rebuild-config-25 | A repeated export replaces the earlier export completely. |
| api-F9 | The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `trust`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|export\|import\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`. |
| rebuild-config-22 | The export refreshes the generated indexes first; when validation still reports errors, or a run is active, it lists the reasons, writes nothing and leaves an earlier export untouched. |
| rebuild-config-23 | The export skill repairs format damage that does not change any meaning (for example a stray character before a title) without asking and names each repair; it asks the user only when the fix needs a decision about content. |
| rebuild-config-24 | Open inbox items never stop an export: they are exported and named, the import puts them into the inbox of the new project without overwriting a file there, and the rebuild report lists them. |
| rebuild-config-27 | The export asks no question and reports, for information only, the rules without a test, the rules verified by review only, and the shortcuts. |
| rebuild-config-37 | The proposed build order puts `data` first and `api` and `integrations` last and leaves out areas whose spec is 'Not applicable' and has no rules. |
| init-26 | `init` also creates the folder `.amber/rebuild/import/` with a short page that says which files belong there and what to do next; when an export already lies there, the summary names `/sdd-amber:rebuild-import` as the next step. |
| init-27 | Only `init` creates `.amber/`; no other skill creates one as a side effect. |
| rebuild-config-26 | The export describes the detected aspects of the source with their current value where it is known: programming language, framework, and every layer besides technology that has a rule or a decision. |
| rebuild-config-28 | The import takes the export from `.amber/rebuild/import/`, either directly in that folder or in one folder inside it; when there is no export, or more than one, it changes nothing in the blueprint and says what to copy where. |
| rebuild-config-29 | The import skill asks one thing: rebuild with everything as it was, or choose from the list of detected aspects what to change, with an optional wish for each chosen aspect; after that it prepares the project without another question. |
| rebuild-config-30 | A layer is set free when one of its aspects is to change and is kept otherwise; changing the programming language or the framework frees the technology layer, and the one of the two that was not chosen is recorded as to be kept. |
| rebuild-config-31 | The choices and wishes are written to `.amber/rebuild/import/choices.md`, which the user may edit before the rebuild starts. |
| rebuild-config-36 | Everything the user was not asked gets a default that is shown in the summary and can be changed in `.amber/rebuild.md` before the start: models from the project settings, old code not used, shortcuts kept, build order from the proposal, a review at the end, and a pause after the architecture only when the technology layer is free. |
| rebuild-config-38 | The old code is used only when the user asks for it and the source project can be reached, and then as reference only, never as a template. |
| rebuild-config-34 | In the imported blueprint every implemented and shortcut rule becomes planned with `Since` reset to `—`, and the original status and `Since` are remembered so both are restored when the tests of the rule pass. |
| rebuild-config-35 | When the technology layer is free, the technology-specific settings (area paths, test paths, test command, test report, lint rules, project-wide lint command, golden command, API export command) are cleared and lint on edit is switched off. |
| rebuild-config-42 | The command line prints `rebuild.md` as JSON. |
| rebuild-config-32 | The import fills a project whose blueprint has no rule, no decision and no audit event at once; in any other project it changes nothing unless replacing is chosen explicitly, and then it first makes a backup of the blueprint and names its place. |
| rebuild-config-33 | The import prepares and validates everything aside first, so an import that fails leaves the project unchanged. |
| rebuild-config-39 | The import refuses to run in the source project itself and while the project has a rebuild that is not archived. |
| rebuild-config-40 | An export in an older blueprint format is migrated during the import, and an export in a newer format is refused with the advice to update the plugin. |
| rebuild-config-41 | The import ends by telling the user that further material may be added to `.amber/rebuild/import/`, that wishes about behavior belong in `.amber/inbox/requests.md`, and that `/sdd-amber:rebuild` in the same project is the next step. |
| rebuild-49 | The architecture, skeleton, tests, code and documentation steps receive the list of files the user added to `.amber/rebuild/import/`; a wish about technology or design there is binding for the architect, and for behavior the rules win over this material. |
| rebuild-50 | A rule that was only planned in the source becomes implemented with `Since: unreleased` when its tests pass in the rebuild. |
| rebuild-51 | Started in a project that is not prepared for a rebuild, the skill changes nothing and names the steps in order: export in the old project, copy the export into the import folder, import here. |
| api-68 | When a rebuild is prepared but not started and the inbox needs nothing, the next action of the project status is starting the rebuild. |
| rebuild-config-F3 | The two steps are the skills `rebuild-export`, started in the old project as `/sdd-amber:rebuild-export`, and `rebuild-import`, started in the new project after `init` as `/sdd-amber:rebuild-import`; both can be started only by the user. |
| rebuild-config-F4 | The user never has to copy anything by hand other than the content of the export folder into the import folder. |

## Assumptions
None.
