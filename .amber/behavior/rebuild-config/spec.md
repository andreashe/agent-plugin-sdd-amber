# Rebuild configuration

<!-- amber:area id=rebuild-config -->

## Purpose
The skill `/sdd-amber:rebuild-config` runs in the source project, asks the user how the rebuild should happen, writes `.amber/rebuild.md` and creates the rebuild target directory with a copy of the blueprint. It serves the user who wants the software rebuilt by a better model.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| rebuild-config-1 | The skill stops when validation reports errors. | implemented | unreleased | test | — |
| rebuild-config-2 | The skill stops when the inbox is not empty and recommends `/sdd-amber:resolve`. | implemented | unreleased | test | — |
| rebuild-config-3 | The user can explicitly choose to continue with a non-empty inbox; this is recorded as `inbox-override: yes` and the open items are listed in the rebuild report. | implemented | unreleased | test | — |
| rebuild-config-4 | The skill shows from the status the rules without a test and the rules verified by review only, and explains that such behavior cannot be verified mechanically; this is informational. | implemented | unreleased | test | — |
| rebuild-config-5 | The skill asks for each layer whether it is kept or set free. | planned | — | test | — |
| rebuild-config-6 | The skill lists all rules and decisions with status shortcut in areas and in layers set to keep, and offers to keep all as they are or to stop so the user can write the desired behavior into the inbox. | implemented | unreleased | test | — |
| rebuild-config-7 | The skill asks for the model per phase (architect, judge, tests, implement, verify, review) and offers the aliases `haiku`, `sonnet`, `opus`, `fable` and `inherit`. | planned | — | test | — |
| rebuild-config-8 | The skill asks whether the old code may be used as reference only (default) or not at all; it can never be used as a template. | implemented | unreleased | test | — |
| rebuild-config-9 | The skill proposes a build order of the areas based on dependencies and leaves out areas whose spec is 'Not applicable' and has no rules; the user can change the order. | implemented | unreleased | test | — |
| rebuild-config-10 | The skill asks whether to pause after the architecture step and whether to run a review at the end. | planned | — | test | — |
| rebuild-config-11 | The rebuild target must not exist or must be empty, must not contain the source project, and the old code is never overwritten in place. | implemented | unreleased | test | D00026 |
| rebuild-config-12 | The configuration file `rebuild.md` has the headings Layers, Models, Options and Build order with `key: value` lines and a numbered build order, and an unknown key is an error. | implemented | unreleased | test | — |
| rebuild-config-13 | The command line can print `rebuild.md` as JSON and write it from a JSON document after running the same preconditions as the skill. | implemented | unreleased | test | — |
| rebuild-config-14 | Creating the target copies `.amber/` without the inbox contents, without `.state/` and without runtime files of an earlier rebuild, and gives the target a fresh `requests.md`. | implemented | unreleased | test | — |
| rebuild-config-15 | The target receives a copy of `audit/` and of `CHANGELOG.md` when it exists, and the reference blocks in `CLAUDE.md` and `AGENTS.md`. | implemented | unreleased | test | — |
| rebuild-config-16 | In the target every implemented and shortcut rule becomes planned with `Since` reset to `—`, and the original status and `Since` are remembered so both are restored when the rule's test passes. | implemented | unreleased | test | — |
| rebuild-config-17 | When the technology layer is free, the target's technology-specific settings (area paths, test paths, test command, test report, lint rules, project-wide lint command, golden command, API export command) are cleared and lint on edit is switched off. | implemented | unreleased | test | — |
| rebuild-config-18 | The target receives no source code, no tests and no documentation. | implemented | unreleased | test | — |
| rebuild-config-19 | The skill ends by telling the user exactly how to start the rebuild: enable the plugin for the target, open a new session in the target (with the source added when old code may be referenced), use a permission mode that accepts file edits, and run `/sdd-amber:rebuild`. | implemented | unreleased | test | — |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| rebuild-config-F1 | The skill is named `rebuild-config`, is started as `/sdd-amber:rebuild-config`, can be started only by the user, and takes no argument. | planned | — | test | build-instructions-v2.md section 5.0 and 5.9 |
| rebuild-config-F2 | A rebuild runs in its own session inside a new target directory, never in the source project. | planned | — | test | build-instructions-v2.md section 5.9 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| rebuild-config-1, rebuild-config-2, rebuild-config-3, rebuild-config-4 | A rebuild freezes the blueprint, so it must start only from a consistent, resolved blueprint. | stated | D00010 |
| rebuild-config-5, rebuild-config-6, rebuild-config-7, rebuild-config-8, rebuild-config-9, rebuild-config-10 | The user decides per layer and per shortcut what a rebuild may change. | stated | D00006 |
| rebuild-config-11, rebuild-config-12, rebuild-config-13, rebuild-config-14, rebuild-config-15, rebuild-config-16, rebuild-config-17, rebuild-config-18, rebuild-config-19 | The rebuild must run inside its own project so that all writes stay inside it. | stated | D00026 |
| rebuild-config-F1, rebuild-config-F2 | Skill name and the rule about a separate session are user mandates. | stated | D00026 |

## Out of scope
Running the rebuild itself (see `rebuild`), and copying source code, tests or documentation into the target.

## Open points
None.
