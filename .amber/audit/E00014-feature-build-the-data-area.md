# E00014 – Build the data area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: data
- Rules: data-1, data-2, data-3, data-4, data-5, data-6, data-7, data-8, data-9, data-10, data-11, data-12, data-13, data-14, data-15, data-16, data-17, data-18, data-19, data-20, data-21, data-22, data-23, data-24, data-25, data-26, data-27, data-28, data-29, data-30, data-31, data-32, data-33, data-34, data-35, data-36, data-37, data-38, data-39, data-40, data-41, data-42, data-43, data-44, data-45, data-46, data-47, data-49, data-50, data-51, data-52, data-53, data-54, data-55, data-56, data-57, data-58, data-59, data-60, data-61, data-62, data-63, data-64, data-65, data-66, data-67, data-68, data-69, data-70, data-71, data-72, data-73, data-74, data-75, data-76, data-77, data-78, data-79, data-80, data-81, data-82, data-83, data-84, data-85, data-86, data-87, data-88, data-89, data-90, data-91, data-92, data-93
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the data area of the plugin: the exact structure and content of every file in a `.amber/` folder, the format version, and the checks and generators that keep them consistent (`validate`, `index`, `decision`, `audit new`, `area add`, `layer add`).

## Business reason
One fixed folder name and one discovery rule let skills, hooks, scripts and other tools find the blueprint. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00014.R1 | The blueprint is the folder `.amber/`, and its root is the nearest directory, starting at the current directory and walking up, that contains `.amber/amber.json`. | see business reason | prompt | data-1 |
| E00014.R2 | A repository may contain several blueprints; one session works with exactly the nearest one. | see business reason | prompt | data-2 |
| E00014.R3 | The project root is the directory that contains `.amber/`, and all relative paths in `amber.json` are relative to it. | see business reason | prompt | data-3 |
| E00014.R4 | Area and layer IDs are the folder names, match `[a-z][a-z0-9]*(-[a-z0-9]+)*`, are at most 30 characters long and are unique across areas and layers. | see business reason | prompt | data-4 |
| E00014.R5 | Areas and layers cannot be renamed; restructuring means creating a new area, removing rules in the old one and adding them in the new one, with a decision record. | see business reason | prompt | data-5 |
| E00014.R6 | Every area and layer folder contains exactly the standard files `spec.md` and a `decisions/` folder with an `index.md`. | see business reason | prompt | data-6 |
| E00014.R7 | The cross-cutting areas `data`, `api` and `integrations` exist in every blueprint; when one does not apply, its Purpose says 'Not applicable.' and its rule table is empty. | see business reason | prompt | data-7 |
| E00014.R8 | `behavior/overview.md` has the sections What and why, Areas (a table with the columns Area, Description and Keywords) and optionally Cross-cutting behavior. | see business reason | prompt | data-8 |
| E00014.R9 | Validation reports an error when an area folder is missing from the overview table or the table lists an area without a folder. | see business reason | prompt | data-9 |
| E00014.R10 | The `spec.md` is the current truth, the `decisions/` are history and reasons, and everything else is subordinate; `CHANGELOG.md`, `docs/` and the source code are outputs and never sources of the blueprint. | see business reason | prompt | data-10 |
| E00014.R11 | A sentence belongs in a spec only if it would still be true after rewriting the code from scratch in another programming language. | see business reason | prompt | data-11 |
| E00014.R12 | Behavior is described in areas and appearance in the design layer; 'there is a delete button' is behavior and 'the delete button is red' is design. | see business reason | prompt | data-12 |
| E00014.R13 | A spec file has the area or layer marker comment, then the sections Purpose, Rules, Fixed requirements, Rationale, Out of scope and Open points in this order, and layer specs add a section Current tools (replaceable) after Rules. | see business reason | prompt | data-13 |
| E00014.R14 | The rule table has the columns ID, Rule, Status, Since, Verify and Decision, and the fixed requirement table has ID, Requirement, Status, Since, Verify and Source. | see business reason | prompt | data-14 |
| E00014.R15 | Rule IDs are `<area>-<n>` and fixed requirement IDs are `<area>-F<n>` (for layers `<layer>-<n>` and `<layer>-F<n>`), with `<n>` a positive integer without leading zeros. | see business reason | prompt | data-15 |
| E00014.R16 | IDs are never reused and never renumbered; the next number is the highest ever used in that table plus one, and removed rules stay in the table. | see business reason | prompt | data-16 |
| E00014.R17 | The status of a rule is one of planned, implemented, shortcut or removed. | see business reason | prompt | data-17 |
| E00014.R18 | A planned rule has `Since` equal to `—`; an implemented rule has `unreleased` until a release replaces it with the version number. | see business reason | prompt | data-18 |
| E00014.R19 | The `Verify` value is `test` (checked by behavior tests tagged with the rule ID) or `review` (checked by a reviewer), and the status report counts the review rules per area. | see business reason | prompt | data-19 |
| E00014.R20 | A rule with status shortcut references a decision with status shortcut. | see business reason | prompt | data-20 |
| E00014.R21 | A removed rule stays in the table, its text struck through, and the removing decision is appended to its Decision column; validation reports a removed rule without a decision. | see business reason | prompt | data-21 |
| E00014.R22 | A change that does not alter behavior edits the rule text in place; a change that does alter behavior marks the old rule removed, adds a new rule with a new ID and links both through a decision record. | see business reason | prompt | data-22 |
| E00014.R23 | A literal pipe character inside a table cell is written with a preceding backslash. | see business reason | prompt | data-23 |
| E00014.R24 | Literal material belonging to a fixed requirement is stored under `attachments/` in the same area and referenced from the row. | see business reason | prompt | data-24 |
| E00014.R25 | The status report warns when a spec file has more than 300 lines. | see business reason | prompt | data-25 |
| E00014.R26 | A rule that references a superseded decision is reported as a warning. | see business reason | prompt | data-26 |
| E00014.R27 | A literal user instruction (a format, a command line, a number) is recorded as a fixed requirement with its source, not as an ordinary rule. | see business reason | prompt | data-27 |
| E00014.R28 | A rebuild must keep fixed requirements exactly. | see business reason | prompt | data-28 |
| E00014.R29 | The Rationale table has the columns Rules, Reason, Basis and Origin, where Basis is `stated`, `derived` or `not stated` and Origin is an audit event or decision ID. | see business reason | prompt | data-29 |
| E00014.R30 | A reason with basis `not stated` is allowed and is never filled in by guessing. | see business reason | prompt | data-30 |
| E00014.R31 | A reason is written in new words with the full substance, and figures, deadlines and names of contracts or laws stay exact. | see business reason | prompt | data-31 |
| E00014.R32 | A reason that changes is edited in place and the change is recorded in the audit or a decision record; the reason of a removed rule stays, struck through, with the rule. | see business reason | prompt | data-32 |
| E00014.R33 | Validation warns when a non-removed rule has no rationale entry and when an entry names an unknown rule. | see business reason | prompt | data-33 |
| E00014.R34 | A business reason that explains a choice between alternatives also goes into the decision record's context. | see business reason | prompt | data-34 |
| E00014.R35 | A decision record is the file `D<nnnnn>-<kebab-title>.md` whose header has exactly the keys Status, Date, Version, Origin, Supersedes and Rules in this order, followed by the sections Context, Decision, Consequences and Alternatives considered. | see business reason | prompt | data-35 |
| E00014.R36 | The status of a decision is `accepted`, `superseded by D<nnnnn>`, `rejected` or `shortcut`, its origin is `user` or `ai`, and its version is `unreleased` until a release replaces it. | see business reason | prompt | data-36 |
| E00014.R37 | After creation only two things in a record may change: its Status line, to superseded, and its Version line, once, from unreleased to a version number. | see business reason | prompt | data-37 |
| E00014.R38 | A decision that supersedes another sets `Supersedes`, and validation reports a supersede link that is not set in both directions and a supersede cycle. | see business reason | prompt | data-38 |
| E00014.R39 | Decision IDs are global per blueprint, five digits, ascending, and allocated only by the command `decision new`, which scans the whole blueprint for the highest ID. | see business reason | prompt | data-39 |
| E00014.R40 | A new decision is created from the template with today's date and `Version: unreleased`, updates the Status line of superseded records, refreshes the index and prints the file path. | see business reason | prompt | data-40 |
| E00014.R41 | The decision file lives in the `decisions/` folder of the area or layer of the first rule listed, or of the area it is mainly about when no rule is listed. | see business reason | prompt | data-41 |
| E00014.R42 | The command to show a decision finds a record wherever it lives and prints its path and content. | see business reason | prompt | data-42 |
| E00014.R43 | The command to renumber gives an unreleased record the next free ID and updates all references; it refuses released records. | see business reason | prompt | data-43 |
| E00014.R44 | Validation reports duplicate decision IDs, a file name that does not match the ID, missing header keys and a decision referenced by a rule that does not exist. | see business reason | prompt | data-44 |
| E00014.R45 | Every `decisions/index.md` is a generated table with the columns ID, Title, Status and Version, and validation reports a stale index. | see business reason | prompt | data-45 |
| E00014.R46 | A decision is required whenever alternatives existed and one was chosen, a rule is removed or replaced, a known workaround is accepted, a preset is adopted, or a rebuild chooses technology. | see business reason | prompt | data-46 |
| E00014.R47 | An inbox file written by a skill, agent or script starts with a header with the keys `source`, `date`, `kind` and `areas`; a file without a header is treated as a human note dated by its modification date. | see business reason | prompt | data-47 |
| E00014.R48 | A finding block has the heading `### F-<chunk-or-source>-<n>: <title>` and the fields Area, Type, Class, Evidence, Proposed text, Reason and Notes. | see business reason | prompt | data-49 |
| E00014.R49 | Every question has the heading `## Q<n> [<area>] <title>` and a mandatory `Select` of `one`, `many` or `text`, a context, evidence, options (one per line, keys `a` to `z`, at most 26), a suggested answer and an answer line. | see business reason | prompt | data-50 |
| E00014.R50 | A question of kind `text` has no options list. | see business reason | prompt | data-51 |
| E00014.R51 | The answer grammar accepts one key for `one`, comma-separated keys or `none` for `many`, single-line text for `text`, `other: <text>` for `one` and `many`, and for every kind an empty answer (unanswered), `skip` and `drop`; anything else is invalid and treated as unanswered. | see business reason | prompt | data-52 |
| E00014.R52 | The inbox is empty when it contains no file other than the archive folder, the generated status file and a blank `requests.md`. | see business reason | prompt | data-53 |
| E00014.R53 | The inbox status document has the state `needs-user` when a question is unanswered or invalid, otherwise `needs-resolve` when answered questions, unprocessed items or a pending `requests.md` exist, otherwise `empty` when the inbox is empty, otherwise `idle`. | see business reason | prompt | data-54 |
| E00014.R54 | Each question in the inbox status has the answer state unanswered, answered, invalid, skipped or dropped, and an answer command with a placeholder to fill in. | see business reason | prompt | data-55 |
| E00014.R55 | The inbox status file is generated, never committed, written atomically and refreshed by every command that changes the inbox. | see business reason | prompt | data-56 |
| E00014.R56 | Validation reports duplicate question IDs, an ID higher than the question counter, a missing or invalid `Select`, options with invalid keys, a text question with options, and an inbox file with a malformed header. | see business reason | prompt | data-57 |
| E00014.R57 | `amber.json` has the keys in the order formatVersion, projectVersion, layers, areaPaths, testPaths, testCommand, testReport, testRuleTagPattern, models, architecture, lintOnEdit, lintRules, lintCheckCommand, goldenCommand, apiExportCommand, presetSources, installedPresets, hooks, extract, rebuild, resolve and counters. | see business reason | prompt | data-58 |
| E00014.R58 | The file is written with two-space indentation and a trailing newline, and unknown keys are preserved when a script rewrites it. | see business reason | prompt | data-59 |
| E00014.R59 | The layers in `amber.json` match the folders under `layers/`, and validation reports a mismatch in either direction. | see business reason | prompt | data-60 |
| E00014.R60 | Model settings accept only the aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit`. | see business reason | prompt | data-61 |
| E00014.R61 | All paths and globs in `amber.json` are relative to the project root with forward slashes, and glob syntax supports `*`, `**`, `?` and `{a,b}`. | see business reason | prompt | data-62 |
| E00014.R62 | All commands in `amber.json` are argument lists, never shell strings. | see business reason | prompt | data-63 |
| E00014.R63 | The test tag pattern is a regular expression with a named group `rule`, with the default `\[(?P<rule>[a-z][a-z0-9-]*-F?[0-9]+)\]`, and a pattern that uses `_` makes scripts translate `_` to `-` in the captured ID. | see business reason | prompt | data-64 |
| E00014.R64 | An area without an entry in the area paths owns a file when one of its path segments equals the area ID. | see business reason | prompt | data-65 |
| E00014.R65 | The question counter is written only by the command line and holds the highest question number ever allocated. | see business reason | prompt | data-66 |
| E00014.R66 | The project version is `0.0.0` before the first release. | see business reason | prompt | data-67 |
| E00014.R67 | The blueprint's `.gitignore` consists of exactly the four lines `.state/`, `status.json`, `progress.json` and `inbox/status.json`. | see business reason | prompt | data-68 |
| E00014.R68 | The local state folder `.amber/.state/` holds only data that can be thrown away at any time. | see business reason | prompt | data-69 |
| E00014.R69 | This specification defines format version 1. | see business reason | prompt | data-70 |
| E00014.R70 | A blueprint with a lower format version needs migration, and a blueprint with a higher format version makes every skill stop with 'update the plugin' and every hook do nothing. | see business reason | prompt | data-71 |
| E00014.R71 | `.amber/README.md` has at most 150 lines, and validation warns above that. | see business reason | prompt | data-72 |
| E00014.R72 | The rulebook has a managed block between `<!-- amber:managed:start version=1 -->` and `<!-- amber:managed:end -->`, a generated block between `<!-- amber:generated:start -->` and `<!-- amber:generated:end -->` listing the areas and layers, and a project-specific section that the plugin never touches. | see business reason | prompt | data-73 |
| E00014.R73 | The managed block is replaced as a whole by migration, and the generated block is rewritten by the index command. | see business reason | prompt | data-74 |
| E00014.R74 | The managed block is written as imperative sentences with the most important rules first and without explanations of history. | see business reason | prompt | data-75 |
| E00014.R75 | The managed block contains: what the blueprint is, the precedence rule, the litmus test, the routing procedure, the feature workflow, how to record decisions, fixed requirements, the inbox rule, the ban on committing and pushing, the test tagging convention, the unchanged-blueprint phrase, the workflow threshold, the architecture triggers, the audit event rule and the rationale rule. | see business reason | prompt | data-76 |
| E00014.R76 | An audit event is the file `E<nnnnn>-<kind>-<short-title>.md` with the kind feature, feature-change, baseline, architecture or rebuild; event files are immutable and their IDs are allocated only by the command line. | see business reason | prompt | data-77 |
| E00014.R77 | An event header has exactly the keys Kind, Date, Source, Areas, Rules, Decisions, Comparison and Relates to in this order, and unused keys hold `—`. | see business reason | prompt | data-78 |
| E00014.R78 | A feature event has the sections Summary, Business reason, Requirements, Readiness, Derived rules and Assumptions; an architecture event has Question, Result and Why and is generated, not written by a model. | see business reason | prompt | data-79 |
| E00014.R79 | Each requirement has the permanent ID `<event-id>.R<n>`, one sentence, an optional reason, the source lines and the implementing rules. | see business reason | prompt | data-80 |
| E00014.R80 | An event never contains the user's wording: the command refuses a summary or requirement that equals a source line after normalization or shares a run of eight or more consecutive words with it, while literal values in backticks are ignored for this check. | see business reason | prompt | data-81 |
| E00014.R81 | Source files given for an event are used only for checks and line references and are never copied. | see business reason | prompt | data-82 |
| E00014.R82 | Creating an event refuses unknown rule or decision IDs, line numbers that do not exist in the source, a requirement without rules unless it is out of scope, a new rule that no requirement maps to, and a feature-change without a related event. | see business reason | prompt | data-83 |
| E00014.R83 | Creating an event freezes the current rule texts in its Derived rules and regenerates the audit index. | see business reason | prompt | data-84 |
| E00014.R84 | The audit index lists features, architecture decisions, baselines and rebuilds sorted by ID, contains no timestamps and no user wording, and names the non-removed behavior rules that no event mentions. | see business reason | prompt | data-85 |
| E00014.R85 | Validation reports an event that does not match its format, a duplicate event ID, an event that names a missing rule, decision, comparison or related event, and an architecture comparison without an event. | see business reason | prompt | data-86 |
| E00014.R86 | A comparison whose result names a winner without a decision record, and a decision that links a missing comparison, are validation errors. | see business reason | prompt | data-87 |
| E00014.R87 | The command to add an area creates the folder with the standard files, adds the overview row with placeholders and refreshes the generated files. | see business reason | prompt | data-88 |
| E00014.R88 | The command to add a layer creates the folder with the standard files, registers it in `amber.json` and refreshes the generated block of the rulebook. | see business reason | prompt | data-89 |
| E00014.R89 | The index command regenerates every decision index, the audit index files and the generated block of the rulebook, and nothing else. | see business reason | prompt | data-90 |
| E00014.R90 | A golden case is a folder under `examples/` with a `case.json` that has a description, the rules it covers, optionally an input and an expected file, a compare mode of `bytes` (default), `text` or `json`, and free-form arguments. | see business reason | prompt | data-91 |
| E00014.R91 | Validation reports a golden case with an invalid `case.json` or one that names missing files. | see business reason | prompt | data-92 |
| E00014.R92 | The header `source` is one of human, extract, review, rebuild, presets, migrate, resolve, hook, implement, architect or external, and `kind` is one of note, feature, finding, question or report. | see business reason | prompt | data-93 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| data-1 | The blueprint is the folder `.amber/`, and its root is the nearest directory, starting at the current directory and walking up, that contains `.amber/amber.json`. |
| data-2 | A repository may contain several blueprints; one session works with exactly the nearest one. |
| data-3 | The project root is the directory that contains `.amber/`, and all relative paths in `amber.json` are relative to it. |
| data-4 | Area and layer IDs are the folder names, match `[a-z][a-z0-9]*(-[a-z0-9]+)*`, are at most 30 characters long and are unique across areas and layers. |
| data-5 | Areas and layers cannot be renamed; restructuring means creating a new area, removing rules in the old one and adding them in the new one, with a decision record. |
| data-6 | Every area and layer folder contains exactly the standard files `spec.md` and a `decisions/` folder with an `index.md`. |
| data-7 | The cross-cutting areas `data`, `api` and `integrations` exist in every blueprint; when one does not apply, its Purpose says 'Not applicable.' and its rule table is empty. |
| data-8 | `behavior/overview.md` has the sections What and why, Areas (a table with the columns Area, Description and Keywords) and optionally Cross-cutting behavior. |
| data-9 | Validation reports an error when an area folder is missing from the overview table or the table lists an area without a folder. |
| data-10 | The `spec.md` is the current truth, the `decisions/` are history and reasons, and everything else is subordinate; `CHANGELOG.md`, `docs/` and the source code are outputs and never sources of the blueprint. |
| data-11 | A sentence belongs in a spec only if it would still be true after rewriting the code from scratch in another programming language. |
| data-12 | Behavior is described in areas and appearance in the design layer; 'there is a delete button' is behavior and 'the delete button is red' is design. |
| data-13 | A spec file has the area or layer marker comment, then the sections Purpose, Rules, Fixed requirements, Rationale, Out of scope and Open points in this order, and layer specs add a section Current tools (replaceable) after Rules. |
| data-14 | The rule table has the columns ID, Rule, Status, Since, Verify and Decision, and the fixed requirement table has ID, Requirement, Status, Since, Verify and Source. |
| data-15 | Rule IDs are `<area>-<n>` and fixed requirement IDs are `<area>-F<n>` (for layers `<layer>-<n>` and `<layer>-F<n>`), with `<n>` a positive integer without leading zeros. |
| data-16 | IDs are never reused and never renumbered; the next number is the highest ever used in that table plus one, and removed rules stay in the table. |
| data-17 | The status of a rule is one of planned, implemented, shortcut or removed. |
| data-18 | A planned rule has `Since` equal to `—`; an implemented rule has `unreleased` until a release replaces it with the version number. |
| data-19 | The `Verify` value is `test` (checked by behavior tests tagged with the rule ID) or `review` (checked by a reviewer), and the status report counts the review rules per area. |
| data-20 | A rule with status shortcut references a decision with status shortcut. |
| data-21 | A removed rule stays in the table, its text struck through, and the removing decision is appended to its Decision column; validation reports a removed rule without a decision. |
| data-22 | A change that does not alter behavior edits the rule text in place; a change that does alter behavior marks the old rule removed, adds a new rule with a new ID and links both through a decision record. |
| data-23 | A literal pipe character inside a table cell is written with a preceding backslash. |
| data-24 | Literal material belonging to a fixed requirement is stored under `attachments/` in the same area and referenced from the row. |
| data-25 | The status report warns when a spec file has more than 300 lines. |
| data-26 | A rule that references a superseded decision is reported as a warning. |
| data-27 | A literal user instruction (a format, a command line, a number) is recorded as a fixed requirement with its source, not as an ordinary rule. |
| data-28 | A rebuild must keep fixed requirements exactly. |
| data-29 | The Rationale table has the columns Rules, Reason, Basis and Origin, where Basis is `stated`, `derived` or `not stated` and Origin is an audit event or decision ID. |
| data-30 | A reason with basis `not stated` is allowed and is never filled in by guessing. |
| data-31 | A reason is written in new words with the full substance, and figures, deadlines and names of contracts or laws stay exact. |
| data-32 | A reason that changes is edited in place and the change is recorded in the audit or a decision record; the reason of a removed rule stays, struck through, with the rule. |
| data-33 | Validation warns when a non-removed rule has no rationale entry and when an entry names an unknown rule. |
| data-34 | A business reason that explains a choice between alternatives also goes into the decision record's context. |
| data-35 | A decision record is the file `D<nnnnn>-<kebab-title>.md` whose header has exactly the keys Status, Date, Version, Origin, Supersedes and Rules in this order, followed by the sections Context, Decision, Consequences and Alternatives considered. |
| data-36 | The status of a decision is `accepted`, `superseded by D<nnnnn>`, `rejected` or `shortcut`, its origin is `user` or `ai`, and its version is `unreleased` until a release replaces it. |
| data-37 | After creation only two things in a record may change: its Status line, to superseded, and its Version line, once, from unreleased to a version number. |
| data-38 | A decision that supersedes another sets `Supersedes`, and validation reports a supersede link that is not set in both directions and a supersede cycle. |
| data-39 | Decision IDs are global per blueprint, five digits, ascending, and allocated only by the command `decision new`, which scans the whole blueprint for the highest ID. |
| data-40 | A new decision is created from the template with today's date and `Version: unreleased`, updates the Status line of superseded records, refreshes the index and prints the file path. |
| data-41 | The decision file lives in the `decisions/` folder of the area or layer of the first rule listed, or of the area it is mainly about when no rule is listed. |
| data-42 | The command to show a decision finds a record wherever it lives and prints its path and content. |
| data-43 | The command to renumber gives an unreleased record the next free ID and updates all references; it refuses released records. |
| data-44 | Validation reports duplicate decision IDs, a file name that does not match the ID, missing header keys and a decision referenced by a rule that does not exist. |
| data-45 | Every `decisions/index.md` is a generated table with the columns ID, Title, Status and Version, and validation reports a stale index. |
| data-46 | A decision is required whenever alternatives existed and one was chosen, a rule is removed or replaced, a known workaround is accepted, a preset is adopted, or a rebuild chooses technology. |
| data-47 | An inbox file written by a skill, agent or script starts with a header with the keys `source`, `date`, `kind` and `areas`; a file without a header is treated as a human note dated by its modification date. |
| data-49 | A finding block has the heading `### F-<chunk-or-source>-<n>: <title>` and the fields Area, Type, Class, Evidence, Proposed text, Reason and Notes. |
| data-50 | Every question has the heading `## Q<n> [<area>] <title>` and a mandatory `Select` of `one`, `many` or `text`, a context, evidence, options (one per line, keys `a` to `z`, at most 26), a suggested answer and an answer line. |
| data-51 | A question of kind `text` has no options list. |
| data-52 | The answer grammar accepts one key for `one`, comma-separated keys or `none` for `many`, single-line text for `text`, `other: <text>` for `one` and `many`, and for every kind an empty answer (unanswered), `skip` and `drop`; anything else is invalid and treated as unanswered. |
| data-53 | The inbox is empty when it contains no file other than the archive folder, the generated status file and a blank `requests.md`. |
| data-54 | The inbox status document has the state `needs-user` when a question is unanswered or invalid, otherwise `needs-resolve` when answered questions, unprocessed items or a pending `requests.md` exist, otherwise `empty` when the inbox is empty, otherwise `idle`. |
| data-55 | Each question in the inbox status has the answer state unanswered, answered, invalid, skipped or dropped, and an answer command with a placeholder to fill in. |
| data-56 | The inbox status file is generated, never committed, written atomically and refreshed by every command that changes the inbox. |
| data-57 | Validation reports duplicate question IDs, an ID higher than the question counter, a missing or invalid `Select`, options with invalid keys, a text question with options, and an inbox file with a malformed header. |
| data-58 | `amber.json` has the keys in the order formatVersion, projectVersion, layers, areaPaths, testPaths, testCommand, testReport, testRuleTagPattern, models, architecture, lintOnEdit, lintRules, lintCheckCommand, goldenCommand, apiExportCommand, presetSources, installedPresets, hooks, extract, rebuild, resolve and counters. |
| data-59 | The file is written with two-space indentation and a trailing newline, and unknown keys are preserved when a script rewrites it. |
| data-60 | The layers in `amber.json` match the folders under `layers/`, and validation reports a mismatch in either direction. |
| data-61 | Model settings accept only the aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit`. |
| data-62 | All paths and globs in `amber.json` are relative to the project root with forward slashes, and glob syntax supports `*`, `**`, `?` and `{a,b}`. |
| data-63 | All commands in `amber.json` are argument lists, never shell strings. |
| data-64 | The test tag pattern is a regular expression with a named group `rule`, with the default `\[(?P<rule>[a-z][a-z0-9-]*-F?[0-9]+)\]`, and a pattern that uses `_` makes scripts translate `_` to `-` in the captured ID. |
| data-65 | An area without an entry in the area paths owns a file when one of its path segments equals the area ID. |
| data-66 | The question counter is written only by the command line and holds the highest question number ever allocated. |
| data-67 | The project version is `0.0.0` before the first release. |
| data-68 | The blueprint's `.gitignore` consists of exactly the four lines `.state/`, `status.json`, `progress.json` and `inbox/status.json`. |
| data-69 | The local state folder `.amber/.state/` holds only data that can be thrown away at any time. |
| data-70 | This specification defines format version 1. |
| data-71 | A blueprint with a lower format version needs migration, and a blueprint with a higher format version makes every skill stop with 'update the plugin' and every hook do nothing. |
| data-72 | `.amber/README.md` has at most 150 lines, and validation warns above that. |
| data-73 | The rulebook has a managed block between `<!-- amber:managed:start version=1 -->` and `<!-- amber:managed:end -->`, a generated block between `<!-- amber:generated:start -->` and `<!-- amber:generated:end -->` listing the areas and layers, and a project-specific section that the plugin never touches. |
| data-74 | The managed block is replaced as a whole by migration, and the generated block is rewritten by the index command. |
| data-75 | The managed block is written as imperative sentences with the most important rules first and without explanations of history. |
| data-76 | The managed block contains: what the blueprint is, the precedence rule, the litmus test, the routing procedure, the feature workflow, how to record decisions, fixed requirements, the inbox rule, the ban on committing and pushing, the test tagging convention, the unchanged-blueprint phrase, the workflow threshold, the architecture triggers, the audit event rule and the rationale rule. |
| data-77 | An audit event is the file `E<nnnnn>-<kind>-<short-title>.md` with the kind feature, feature-change, baseline, architecture or rebuild; event files are immutable and their IDs are allocated only by the command line. |
| data-78 | An event header has exactly the keys Kind, Date, Source, Areas, Rules, Decisions, Comparison and Relates to in this order, and unused keys hold `—`. |
| data-79 | A feature event has the sections Summary, Business reason, Requirements, Readiness, Derived rules and Assumptions; an architecture event has Question, Result and Why and is generated, not written by a model. |
| data-80 | Each requirement has the permanent ID `<event-id>.R<n>`, one sentence, an optional reason, the source lines and the implementing rules. |
| data-81 | An event never contains the user's wording: the command refuses a summary or requirement that equals a source line after normalization or shares a run of eight or more consecutive words with it, while literal values in backticks are ignored for this check. |
| data-82 | Source files given for an event are used only for checks and line references and are never copied. |
| data-83 | Creating an event refuses unknown rule or decision IDs, line numbers that do not exist in the source, a requirement without rules unless it is out of scope, a new rule that no requirement maps to, and a feature-change without a related event. |
| data-84 | Creating an event freezes the current rule texts in its Derived rules and regenerates the audit index. |
| data-85 | The audit index lists features, architecture decisions, baselines and rebuilds sorted by ID, contains no timestamps and no user wording, and names the non-removed behavior rules that no event mentions. |
| data-86 | Validation reports an event that does not match its format, a duplicate event ID, an event that names a missing rule, decision, comparison or related event, and an architecture comparison without an event. |
| data-87 | A comparison whose result names a winner without a decision record, and a decision that links a missing comparison, are validation errors. |
| data-88 | The command to add an area creates the folder with the standard files, adds the overview row with placeholders and refreshes the generated files. |
| data-89 | The command to add a layer creates the folder with the standard files, registers it in `amber.json` and refreshes the generated block of the rulebook. |
| data-90 | The index command regenerates every decision index, the audit index files and the generated block of the rulebook, and nothing else. |
| data-91 | A golden case is a folder under `examples/` with a `case.json` that has a description, the rules it covers, optionally an input and an expected file, a compare mode of `bytes` (default), `text` or `json`, and free-form arguments. |
| data-92 | Validation reports a golden case with an invalid `case.json` or one that names missing files. |
| data-93 | The header `source` is one of human, extract, review, rebuild, presets, migrate, resolve, hook, implement, architect or external, and `kind` is one of note, feature, finding, question or report. |

## Assumptions
None.
