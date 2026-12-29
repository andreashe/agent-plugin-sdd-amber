# Data

<!-- amber:area id=data -->

## Purpose
The exact structure and content of every file in a `.amber/` folder, the format version, and the checks and generators that keep them consistent (`validate`, `index`, `decision`, `audit new`, `area add`, `layer add`). The plugin's own persisted data are these files; a rebuild must keep every format exactly.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| data-1 | The blueprint is the folder `.amber/`, and its root is the nearest directory, starting at the current directory and walking up, that contains `.amber/amber.json`. | implemented | 0.1.0 | test | D00002 |
| data-2 | A repository may contain several blueprints; one session works with exactly the nearest one. | implemented | 0.1.0 | test | — |
| data-3 | The project root is the directory that contains `.amber/`, and all relative paths in `amber.json` are relative to it. | implemented | 0.1.0 | test | — |
| data-4 | Area and layer IDs are the folder names, match `[a-z][a-z0-9]*(-[a-z0-9]+)*`, are at most 30 characters long and are unique across areas and layers. | implemented | 0.1.0 | test | — |
| data-5 | Areas and layers cannot be renamed; restructuring means creating a new area, removing rules in the old one and adding them in the new one, with a decision record. | implemented | unreleased | review | — |
| data-6 | Every area and layer folder contains exactly the standard files `spec.md` and a `decisions/` folder with an `index.md`. | implemented | 0.1.0 | test | — |
| data-7 | The cross-cutting areas `data`, `api` and `integrations` exist in every blueprint; when one does not apply, its Purpose says 'Not applicable.' and its rule table is empty. | implemented | 0.1.0 | test | — |
| data-8 | `behavior/overview.md` has the sections What and why, Areas (a table with the columns Area, Description and Keywords) and optionally Cross-cutting behavior. | implemented | 0.1.0 | test | — |
| data-9 | Validation reports an error when an area folder is missing from the overview table or the table lists an area without a folder. | implemented | 0.1.0 | test | — |
| data-10 | The `spec.md` is the current truth, the `decisions/` are history and reasons, and everything else is subordinate; `CHANGELOG.md`, `docs/` and the source code are outputs and never sources of the blueprint. | implemented | unreleased | review | D00004 |
| data-11 | A sentence belongs in a spec only if it would still be true after rewriting the code from scratch in another programming language. | implemented | unreleased | review | D00005 |
| data-12 | Behavior is described in areas and appearance in the design layer; 'there is a delete button' is behavior and 'the delete button is red' is design. | implemented | unreleased | review | D00006 |
| data-13 | A spec file has the area or layer marker comment, then the sections Purpose, Rules, Fixed requirements, Rationale, Out of scope and Open points in this order, and layer specs add a section Current tools (replaceable) after Rules. | implemented | 0.1.0 | test | D00007 |
| data-14 | The rule table has the columns ID, Rule, Status, Since, Verify and Decision, and the fixed requirement table has ID, Requirement, Status, Since, Verify and Source. | implemented | 0.1.0 | test | — |
| data-15 | Rule IDs are `<area>-<n>` and fixed requirement IDs are `<area>-F<n>` (for layers `<layer>-<n>` and `<layer>-F<n>`), with `<n>` a positive integer without leading zeros. | implemented | 0.1.0 | test | D00007 |
| data-16 | IDs are never reused and never renumbered; the next number is the highest ever used in that table plus one, and removed rules stay in the table. | implemented | 0.1.0 | test | D00007 |
| data-17 | The status of a rule is one of planned, implemented, shortcut or removed. | implemented | 0.1.0 | test | — |
| data-18 | A planned rule has `Since` equal to `—`; an implemented rule has `unreleased` until a release replaces it with the version number. | implemented | 0.1.0 | test | — |
| data-19 | The `Verify` value is `test` (checked by behavior tests tagged with the rule ID) or `review` (checked by a reviewer), and the status report counts the review rules per area. | implemented | 0.1.0 | test | — |
| data-20 | A rule with status shortcut references a decision with status shortcut. | implemented | 0.1.0 | test | — |
| data-21 | A removed rule stays in the table, its text struck through, and the removing decision is appended to its Decision column; validation reports a removed rule without a decision. | implemented | 0.1.0 | test | — |
| data-22 | A change that does not alter behavior edits the rule text in place; a change that does alter behavior marks the old rule removed, adds a new rule with a new ID and links both through a decision record. | implemented | unreleased | review | D00007 |
| data-23 | A literal pipe character inside a table cell is written with a preceding backslash. | implemented | 0.1.0 | test | — |
| data-24 | Literal material belonging to a fixed requirement is stored under `attachments/` in the same area and referenced from the row. | implemented | unreleased | review | — |
| data-25 | The status report warns when a spec file has more than 300 lines. | implemented | 0.1.0 | test | — |
| data-26 | A rule that references a superseded decision is reported as a warning. | implemented | 0.1.0 | test | — |
| data-27 | A literal user instruction (a format, a command line, a number) is recorded as a fixed requirement with its source, not as an ordinary rule. | implemented | unreleased | review | D00011 |
| data-28 | A rebuild must keep fixed requirements exactly. | implemented | unreleased | test | — |
| data-29 | The Rationale table has the columns Rules, Reason, Basis and Origin, where Basis is `stated`, `derived` or `not stated` and Origin is an audit event or decision ID. | implemented | 0.1.0 | test | D00038 |
| data-30 | A reason with basis `not stated` is allowed and is never filled in by guessing. | implemented | unreleased | test | — |
| data-31 | A reason is written in new words with the full substance, and figures, deadlines and names of contracts or laws stay exact. | implemented | unreleased | review | — |
| data-32 | ~~A reason that changes is edited in place and the change is recorded in the audit or a decision record; the reason of a removed rule stays, struck through, with the rule.~~ | removed | — | test | D00149 |
| data-33 | Validation warns when a non-removed rule has no rationale entry and when an entry names an unknown rule. | implemented | 0.1.0 | test | — |
| data-34 | A business reason that explains a choice between alternatives also goes into the decision record's context. | implemented | unreleased | review | — |
| data-35 | A decision record is the file `D<nnnnn>-<kebab-title>.md` whose header has exactly the keys Status, Date, Version, Origin, Supersedes and Rules in this order, followed by the sections Context, Decision, Consequences and Alternatives considered. | implemented | 0.1.0 | test | D00008 |
| data-36 | The status of a decision is `accepted`, `superseded by D<nnnnn>`, `rejected` or `shortcut`, its origin is `user` or `ai`, and its version is `unreleased` until a release replaces it. | implemented | 0.1.0 | test | — |
| data-37 | After creation only two things in a record may change: its Status line, to superseded, and its Version line, once, from unreleased to a version number. | implemented | 0.1.0 | test | D00008 |
| data-38 | A decision that supersedes another sets `Supersedes`, and validation reports a supersede link that is not set in both directions and a supersede cycle. | implemented | 0.1.0 | test | — |
| data-39 | Decision IDs are global per blueprint, five digits, ascending, and allocated only by the command `decision new`, which scans the whole blueprint for the highest ID. | implemented | 0.1.0 | test | D00009 |
| data-40 | A new decision is created from the template with today's date and `Version: unreleased`, updates the Status line of superseded records, refreshes the index and prints the file path. | implemented | 0.1.0 | test | — |
| data-41 | The decision file lives in the `decisions/` folder of the area or layer of the first rule listed, or of the area it is mainly about when no rule is listed. | implemented | 0.1.0 | test | — |
| data-42 | The command to show a decision finds a record wherever it lives and prints its path and content. | implemented | 0.1.0 | test | — |
| data-43 | The command to renumber gives an unreleased record the next free ID and updates all references; it refuses released records. | implemented | 0.1.0 | test | — |
| data-44 | Validation reports duplicate decision IDs, a file name that does not match the ID, missing header keys and a decision referenced by a rule that does not exist. | implemented | 0.1.0 | test | — |
| data-45 | Every `decisions/index.md` is a generated table with the columns ID, Title, Status and Version, and validation reports a stale index. | implemented | 0.1.0 | test | D00009 |
| data-46 | A decision is required whenever alternatives existed and one was chosen, a rule is removed or replaced, a known workaround is accepted, a preset is adopted, or a rebuild chooses technology. | implemented | unreleased | review | — |
| data-47 | An inbox file written by a skill, agent or script starts with a header with the keys `source`, `date`, `kind` and `areas`; a file without a header is treated as a human note dated by its modification date. | implemented | 0.1.0 | test | — |
| data-48 | ~~The header `source` is one of human, extract, review, rebuild, presets, migrate, resolve or hook, and `kind` is one of note, feature, finding, question or report.~~ | removed | — | test | D00097 |
| data-49 | A finding block has the heading `### F-<chunk-or-source>-<n>: <title>` and the fields Area, Type, Class, Evidence, Proposed text, Reason and Notes. | implemented | unreleased | test | — |
| data-50 | Every question has the heading `## Q<n> [<area>] <title>` and a mandatory `Select` of `one`, `many` or `text`, a context, evidence, options (one per line, keys `a` to `z`, at most 26), a suggested answer and an answer line. | implemented | 0.1.0 | test | — |
| data-51 | A question of kind `text` has no options list. | implemented | 0.1.0 | test | — |
| data-52 | The answer grammar accepts one key for `one`, comma-separated keys or `none` for `many`, single-line text for `text`, `other: <text>` for `one` and `many`, and for every kind an empty answer (unanswered), `skip` and `drop`; anything else is invalid and treated as unanswered. | implemented | 0.1.0 | test | — |
| data-53 | The inbox is empty when it contains no file other than the archive folder, the generated status file and a blank `requests.md`. | implemented | 0.1.0 | test | — |
| data-54 | The inbox status document has the state `needs-user` when a question is unanswered or invalid, otherwise `needs-resolve` when answered questions, unprocessed items or a pending `requests.md` exist, otherwise `empty` when the inbox is empty, otherwise `idle`. | implemented | 0.1.0 | test | — |
| data-55 | Each question in the inbox status has the answer state unanswered, answered, invalid, skipped or dropped, and an answer command with a placeholder to fill in. | implemented | 0.1.0 | test | — |
| data-56 | The inbox status file is generated, never committed, written atomically and refreshed by every command that changes the inbox. | implemented | 0.1.0 | test | — |
| data-57 | Validation reports duplicate question IDs, an ID higher than the question counter, a missing or invalid `Select`, options with invalid keys, a text question with options, and an inbox file with a malformed header. | implemented | 0.1.0 | test | — |
| data-58 | ~~`amber.json` has the keys in the order formatVersion, projectVersion, layers, areaPaths, testPaths, testCommand, testReport, testRuleTagPattern, models, architecture, lintOnEdit, lintRules, lintCheckCommand, goldenCommand, apiExportCommand, presetSources, installedPresets, hooks, extract, rebuild, resolve and counters.~~ | removed | 0.1.0 | test | D00132 |
| data-59 | The file is written with two-space indentation and a trailing newline, and unknown keys are preserved when a script rewrites it. | implemented | 0.1.0 | test | — |
| data-60 | The layers in `amber.json` match the folders under `layers/`, and validation reports a mismatch in either direction. | implemented | 0.1.0 | test | — |
| data-61 | Model settings accept only the aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit`. | implemented | 0.1.0 | test | — |
| data-62 | All paths and globs in `amber.json` are relative to the project root with forward slashes, and glob syntax supports `*`, `**`, `?` and `{a,b}`. | implemented | 0.1.0 | test | — |
| data-63 | All commands in `amber.json` are argument lists, never shell strings. | implemented | 0.1.0 | test | — |
| data-64 | The test tag pattern is a regular expression with a named group `rule`, with the default `\[(?P<rule>[a-z][a-z0-9-]*-F?[0-9]+)\]`, and a pattern that uses `_` makes scripts translate `_` to `-` in the captured ID. | implemented | 0.1.0 | test | — |
| data-65 | An area without an entry in the area paths owns a file when one of its path segments equals the area ID. | implemented | 0.1.0 | test | — |
| data-66 | The question counter is written only by the command line and holds the highest question number ever allocated. | implemented | 0.1.0 | test | — |
| data-67 | The project version is `0.0.0` before the first release. | implemented | unreleased | test | — |
| data-68 | ~~The blueprint's `.gitignore` consists of exactly the four lines `.state/`, `status.json`, `progress.json` and `inbox/status.json`.~~ | removed | 0.1.0 | test | D00135 |
| data-69 | The local state folder `.amber/.state/` holds only data that can be thrown away at any time. | implemented | unreleased | review | — |
| data-70 | This specification defines format version 1. | implemented | unreleased | test | — |
| data-71 | A blueprint with a lower format version needs migration, and a blueprint with a higher format version makes every skill stop with 'update the plugin' and every hook do nothing. | implemented | 0.1.0 | test | — |
| data-72 | `.amber/README.md` has at most 150 lines, and validation warns above that. | implemented | 0.1.0 | test | — |
| data-73 | The rulebook has a managed block between `<!-- amber:managed:start version=1 -->` and `<!-- amber:managed:end -->`, a generated block between `<!-- amber:generated:start -->` and `<!-- amber:generated:end -->` listing the areas and layers, and a project-specific section that the plugin never touches. | implemented | 0.1.0 | test | — |
| data-74 | The managed block is replaced as a whole by migration, and the generated block is rewritten by the index command. | implemented | 0.1.0 | test | — |
| data-75 | The managed block is written as imperative sentences with the most important rules first and without explanations of history. | implemented | unreleased | review | — |
| data-76 | The managed block contains: what the blueprint is, the precedence rule, the litmus test, the routing procedure, the feature workflow, how to record decisions, fixed requirements, the inbox rule, the ban on committing and pushing, the test tagging convention, the unchanged-blueprint phrase, the workflow threshold, the architecture triggers, the audit event rule and the rationale rule. | implemented | 0.1.0 | test | — |
| data-77 | An audit event is the file `E<nnnnn>-<kind>-<short-title>.md` with the kind feature, feature-change, baseline, architecture or rebuild; event files are immutable and their IDs are allocated only by the command line. | implemented | 0.1.0 | test | D00034 |
| data-78 | An event header has exactly the keys Kind, Date, Source, Areas, Rules, Decisions, Comparison and Relates to in this order, and unused keys hold `—`. | implemented | 0.1.0 | test | — |
| data-79 | A feature event has the sections Summary, Business reason, Requirements, Readiness, Derived rules and Assumptions; an architecture event has Question, Result and Why and is generated, not written by a model. | implemented | 0.1.0 | test | — |
| data-80 | Each requirement has the permanent ID `<event-id>.R<n>`, one sentence, an optional reason, the source lines and the implementing rules. | implemented | 0.1.0 | test | — |
| data-81 | An event never contains the user's wording: the command refuses a summary or requirement that equals a source line after normalization or shares a run of eight or more consecutive words with it, while literal values in backticks are ignored for this check. | implemented | 0.1.0 | test | D00037 |
| data-82 | Source files given for an event are used only for checks and line references and are never copied. | implemented | 0.1.0 | test | D00037 |
| data-83 | Creating an event refuses unknown rule or decision IDs, line numbers that do not exist in the source, a requirement without rules unless it is out of scope, a new rule that no requirement maps to, and a feature-change without a related event. | implemented | 0.1.0 | test | — |
| data-84 | Creating an event freezes the current rule texts in its Derived rules and regenerates the audit index. | implemented | 0.1.0 | test | — |
| data-85 | The audit index lists features, architecture decisions, baselines and rebuilds sorted by ID, contains no timestamps and no user wording, and names the non-removed behavior rules that no event mentions. | implemented | 0.1.0 | test | — |
| data-86 | Validation reports an event that does not match its format, a duplicate event ID, an event that names a missing rule, decision, comparison or related event, and an architecture comparison without an event. | implemented | 0.1.0 | test | — |
| data-87 | A comparison whose result names a winner without a decision record, and a decision that links a missing comparison, are validation errors. | implemented | 0.1.0 | test | — |
| data-88 | The command to add an area creates the folder with the standard files, adds the overview row with placeholders and refreshes the generated files. | implemented | 0.1.0 | test | — |
| data-89 | The command to add a layer creates the folder with the standard files, registers it in `amber.json` and refreshes the generated block of the rulebook. | implemented | 0.1.0 | test | — |
| data-90 | The index command regenerates every decision index, the audit index files and the generated block of the rulebook, and nothing else. | implemented | 0.1.0 | test | — |
| data-91 | A golden case is a folder under `examples/` with a `case.json` that has a description, the rules it covers, optionally an input and an expected file, a compare mode of `bytes` (default), `text` or `json`, and free-form arguments. | implemented | 0.1.0 | test | — |
| data-92 | Validation reports a golden case with an invalid `case.json` or one that names missing files. | implemented | 0.1.0 | test | — |
| data-93 | The header `source` is one of human, extract, review, rebuild, presets, migrate, resolve, hook, implement, architect or external, and `kind` is one of note, feature, finding, question or report. | implemented | 0.1.0 | test | D00097 |
| data-94 | Processes that change blueprint files at the same time never lose an update and never give out the same ID twice; a crashed process leaves no lock behind. | implemented | 0.1.0 | test | D00119 |
| data-95 | `amber.json` has the keys in the order formatVersion, projectVersion, layers, areaPaths, testPaths, testCommand, testReport, testRuleTagPattern, models, architecture, lintOnEdit, lintRules, lintCheckCommand, goldenCommand, apiExportCommand, presetSources, installedPresets, hooks, extract, rebuild, implement, resolve, inbox, notifications and counters. | implemented | 0.2.0 | test | D00132 |
| data-96 | The blueprint's `.gitignore` consists of exactly the six lines `.state/`, `status.json`, `progress.json`, `inbox/status.json`, `inbox/request.json` and `runtime-session-id`; an older blueprint gets a missing line when the file concerned is first written. | implemented | 0.2.0 | test | D00135 |
| data-97 | The file `.amber/audit/evidence.json`, written only by the command line, holds per rule the reviewer's verdict with file, lines and a hash of these lines, the archived wishes with accepted lines, and the accepted open requirements; it contains no timestamps and no user wording. | implemented | 0.2.0 | test | D00139 |
| data-98 | A named place counts as outdated when its lines no longer stand anywhere in that file; moving them inside the file does not outdate it. | implemented | 0.2.0 | test | D00139 |
| data-99 | A reason that changes is edited in place and the change is recorded in the audit or a decision record; the reason of a removed rule stays in the table unchanged. | implemented | unreleased | review | D00149 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| data-F1 | The blueprint folder is named `.amber` and the program and plugin are named `sdd-amber`. | implemented | unreleased | test | build-instructions-v2.md section 1.2 |
| data-F2 | `requests.md` has exactly the content: the heading `# Requests`, a blank line and the comment `<!-- Write new features, changes or corrections below this line, in your own words.`, `     Several wishes are fine. Then run /sdd-amber:resolve.`, `     This file is emptied again once its content has been taken over. -->`. | implemented | 0.1.0 | test | build-instructions-v2.md section 3.8 |
| data-F3 | Question IDs are `Q<n>`, unique for the whole lifetime of the blueprint. | implemented | 0.1.0 | test | build-instructions-v2.md section 3.8 |
| data-F4 | Decision IDs have five digits (`D00001`), audit events `E00001` with requirements `E00001.R1`, and comparisons `A00001`; beyond 99999 the number simply gets longer. | implemented | 0.1.0 | test | build-instructions-v2.md section 3.4 and 13.1 |
| data-F5 | The audit trail records feature requests as summary and requirements, never verbatim. | implemented | 0.1.0 | test | build-instructions-v2.md section 3.14 |
| data-F6 | Every spec has a Rationale section whose entries have the basis `stated`, `derived` or `not stated`. | implemented | unreleased | test | build-instructions-v2.md section 3.3 |
| data-F7 | Behavior is always carried over in a rebuild and layers are chosen per rebuild, keep or free; a layer set to free is not deleted. | implemented | unreleased | test | build-instructions-v2.md section 3.7 |
| data-F8 | Decision records are never deleted or rewritten, only superseded. | implemented | unreleased | review | build-instructions-v2.md section 3.4 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| data-1, data-2, data-3, data-4, data-5, data-6, data-7 | One fixed folder name and one discovery rule let skills, hooks, scripts and other tools find the blueprint. | stated | D00002 |
| data-8, data-9 | Routing a request to the right area depends on a fixed overview file. | stated | D00002 |
| data-10, data-11, data-12 | Everyone must be able to tell what is current truth, and outdated information must never win. | stated | D00004 |
| data-13, data-14, data-15, data-16, data-17, data-18, data-19, data-20, data-21, data-22, data-23, data-24, data-25, data-26 | Rules need permanent identity so that tests, audit events and the changelog stay meaningful. | stated | D00007 |
| data-27, data-28 | Fixed requirements protect literal user instructions from 'improvements'. | stated | D00011 |
| data-29, data-30, data-31, data-32, data-33, data-34 | The business reason is part of the specification and must never be lost or invented. | stated | D00038 |
| data-35, data-36, data-37, data-38, data-39, data-40, data-41, data-42, data-43, data-44, data-45, data-46 | Reasons for choices must survive, and IDs and indexes must not drift. | stated | D00008 |
| data-47, data-48, data-49, data-50, data-51, data-52, data-53, data-54, data-55, data-56, data-57 | The inbox is the single place for undecided items and its formats must be parseable by scripts and other systems. | stated | D00010 |
| data-58, data-59, data-60, data-61, data-62, data-63, data-64, data-65, data-66, data-67, data-68, data-69 | Project settings must be machine-readable, stable and safe. | stated | D00016 |
| data-70, data-71 | A blueprint written by a different plugin version must be handled predictably. | stated | D00002 |
| data-72, data-73, data-74, data-75, data-76 | The rulebook is loaded in every session, so its size and structure are bounded and owned by the right party. | stated | D00012 |
| data-77, data-78, data-79, data-80, data-81, data-82, data-83, data-84, data-85, data-86, data-87 | The audit trail must show which requirements were asked for and whether they are done, without the user's words. | stated | D00034 |
| data-88, data-89, data-90 | Standard areas and layers must be created the same way every time. | derived | D00014 |
| data-91, data-92 | Golden files let a rebuild verify interfaces independent of technology. | stated | D00011 |
| data-93 | Every skill and agent that writes to the inbox must be able to name itself as the source, so an item stays traceable. | derived | D00097 |
| data-F1, data-F2, data-F3, data-F4, data-F5, data-F6, data-F7, data-F8 | Names, the template text and exact formats are user mandates. | stated | D00002 |
| data-94 | Parallel agents and hooks write the same files; the blueprint must stay consistent. | stated | D00119 |
| data-95, data-96 | The settings and the local files grew by the exchange with other systems. | derived | D00132 |
| data-97, data-98 | The user wants to rely on it that every wish is built and proven, with as little checking of their own as possible and without long runs. | stated | D00139 |
| data-99 | The history of a reason must be findable without making the table hard to read. | derived | D00149 |

## Out of scope
Source code structure, how tests are run (see `api`), and external systems (see `integrations`).

## Open points
None.
