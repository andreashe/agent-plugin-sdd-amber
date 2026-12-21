# E00009 – Build the rebuild-config area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: rebuild-config
- Rules: rebuild-config-1, rebuild-config-2, rebuild-config-3, rebuild-config-4, rebuild-config-5, rebuild-config-6, rebuild-config-7, rebuild-config-8, rebuild-config-9, rebuild-config-10, rebuild-config-11, rebuild-config-12, rebuild-config-13, rebuild-config-14, rebuild-config-15, rebuild-config-16, rebuild-config-17, rebuild-config-18, rebuild-config-19
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the rebuild-config area of the plugin: the skill `/sdd-amber:rebuild-config` runs in the source project, asks the user how the rebuild should happen, writes `.amber/rebuild.md` and creates the rebuild target directory with a copy of the blueprint.

## Business reason
A rebuild freezes the blueprint, so it must start only from a consistent, resolved blueprint. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00009.R1 | The skill stops when validation reports errors. | see business reason | prompt | rebuild-config-1 |
| E00009.R2 | The skill stops when the inbox is not empty and recommends `/sdd-amber:resolve`. | see business reason | prompt | rebuild-config-2 |
| E00009.R3 | The user can explicitly choose to continue with a non-empty inbox; this is recorded as `inbox-override: yes` and the open items are listed in the rebuild report. | see business reason | prompt | rebuild-config-3 |
| E00009.R4 | The skill shows from the status the rules without a test and the rules verified by review only, and explains that such behavior cannot be verified mechanically; this is informational. | see business reason | prompt | rebuild-config-4 |
| E00009.R5 | The skill asks for each layer whether it is kept or set free. | see business reason | prompt | rebuild-config-5 |
| E00009.R6 | The skill lists all rules and decisions with status shortcut in areas and in layers set to keep, and offers to keep all as they are or to stop so the user can write the desired behavior into the inbox. | see business reason | prompt | rebuild-config-6 |
| E00009.R7 | The skill asks for the model per phase (architect, judge, tests, implement, verify, review) and offers the aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit`. | see business reason | prompt | rebuild-config-7 |
| E00009.R8 | The skill asks whether the old code may be used as reference only (default) or not at all; it can never be used as a template. | see business reason | prompt | rebuild-config-8 |
| E00009.R9 | The skill proposes a build order of the areas based on dependencies and leaves out areas whose spec is 'Not applicable' and has no rules; the user can change the order. | see business reason | prompt | rebuild-config-9 |
| E00009.R10 | The skill asks whether to pause after the architecture step and whether to run a review at the end. | see business reason | prompt | rebuild-config-10 |
| E00009.R11 | The rebuild target must not exist or must be empty, must not contain the source project, and the old code is never overwritten in place. | see business reason | prompt | rebuild-config-11 |
| E00009.R12 | The configuration file `rebuild.md` has the headings Layers, Models, Options and Build order with `key: value` lines and a numbered build order, and an unknown key is an error. | see business reason | prompt | rebuild-config-12 |
| E00009.R13 | The command line can print `rebuild.md` as JSON and write it from a JSON document after running the same preconditions as the skill. | see business reason | prompt | rebuild-config-13 |
| E00009.R14 | Creating the target copies `.amber/` without the inbox contents, without `.state/` and without runtime files of an earlier rebuild, and gives the target a fresh `requests.md`. | see business reason | prompt | rebuild-config-14 |
| E00009.R15 | The target receives a copy of `audit/` and of `CHANGELOG.md` when it exists, and the reference blocks in `CLAUDE.md` and `AGENTS.md`. | see business reason | prompt | rebuild-config-15 |
| E00009.R16 | In the target every implemented and shortcut rule becomes planned with `Since` reset to `—`, and the original status and `Since` are remembered so both are restored when the rule's test passes. | see business reason | prompt | rebuild-config-16 |
| E00009.R17 | When the technology layer is free, the target's technology-specific settings (area paths, test paths, test command, test report, lint rules, project-wide lint command, golden command, API export command) are cleared and lint on edit is switched off. | see business reason | prompt | rebuild-config-17 |
| E00009.R18 | The target receives no source code, no tests and no documentation. | see business reason | prompt | rebuild-config-18 |
| E00009.R19 | The skill ends by telling the user exactly how to start the rebuild: enable the plugin for the target, open a new session in the target (with the source added when old code may be referenced), use a permission mode that accepts file edits, and run `/sdd-amber:rebuild`. | see business reason | prompt | rebuild-config-19 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| rebuild-config-1 | The skill stops when validation reports errors. |
| rebuild-config-2 | The skill stops when the inbox is not empty and recommends `/sdd-amber:resolve`. |
| rebuild-config-3 | The user can explicitly choose to continue with a non-empty inbox; this is recorded as `inbox-override: yes` and the open items are listed in the rebuild report. |
| rebuild-config-4 | The skill shows from the status the rules without a test and the rules verified by review only, and explains that such behavior cannot be verified mechanically; this is informational. |
| rebuild-config-5 | The skill asks for each layer whether it is kept or set free. |
| rebuild-config-6 | The skill lists all rules and decisions with status shortcut in areas and in layers set to keep, and offers to keep all as they are or to stop so the user can write the desired behavior into the inbox. |
| rebuild-config-7 | The skill asks for the model per phase (architect, judge, tests, implement, verify, review) and offers the aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit`. |
| rebuild-config-8 | The skill asks whether the old code may be used as reference only (default) or not at all; it can never be used as a template. |
| rebuild-config-9 | The skill proposes a build order of the areas based on dependencies and leaves out areas whose spec is 'Not applicable' and has no rules; the user can change the order. |
| rebuild-config-10 | The skill asks whether to pause after the architecture step and whether to run a review at the end. |
| rebuild-config-11 | The rebuild target must not exist or must be empty, must not contain the source project, and the old code is never overwritten in place. |
| rebuild-config-12 | The configuration file `rebuild.md` has the headings Layers, Models, Options and Build order with `key: value` lines and a numbered build order, and an unknown key is an error. |
| rebuild-config-13 | The command line can print `rebuild.md` as JSON and write it from a JSON document after running the same preconditions as the skill. |
| rebuild-config-14 | Creating the target copies `.amber/` without the inbox contents, without `.state/` and without runtime files of an earlier rebuild, and gives the target a fresh `requests.md`. |
| rebuild-config-15 | The target receives a copy of `audit/` and of `CHANGELOG.md` when it exists, and the reference blocks in `CLAUDE.md` and `AGENTS.md`. |
| rebuild-config-16 | In the target every implemented and shortcut rule becomes planned with `Since` reset to `—`, and the original status and `Since` are remembered so both are restored when the rule's test passes. |
| rebuild-config-17 | When the technology layer is free, the target's technology-specific settings (area paths, test paths, test command, test report, lint rules, project-wide lint command, golden command, API export command) are cleared and lint on edit is switched off. |
| rebuild-config-18 | The target receives no source code, no tests and no documentation. |
| rebuild-config-19 | The skill ends by telling the user exactly how to start the rebuild: enable the plugin for the target, open a new session in the target (with the source added when old code may be referenced), use a permission mode that accepts file edits, and run `/sdd-amber:rebuild`. |

## Assumptions
None.
