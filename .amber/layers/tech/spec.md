# Technology

<!-- amber:layer id=tech -->

## Purpose
The language, structure and platform choices of the plugin and the reasons for them. A rebuild may set this layer free; the behavior in `behavior/` stays.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| tech-1 | All plugin logic is written in Python 3.9 or newer using only the standard library. | implemented | 0.1.0 | test | D00013 |
| tech-2 | ~~The plugin has no third-party dependency, no installation step and no network access.~~ | removed | — | test | D00132 |
| tech-3 | All logic lives in one Python package that is exposed through one command-line program with subcommands. | implemented | unreleased | test | D00014 |
| tech-4 | Skills call the bare command `sdd-amber`, hooks call the launcher by its quoted absolute plugin path, and agent prompts use the absolute launcher path. | implemented | unreleased | test | D00014, D00044 |
| tech-5 | The package's module folders follow the area mapping in `amber.json`: each skill's command-line code lives in its own module folder, and shared run-engine code lives in a `runs` module. | implemented | unreleased | test | — |
| tech-6 | ~~The module folder names are `init`, `presets`, `extract`, `inbox`, `audit`, `status`, `review`, `release`, `migrate`, `rebuild_config`, `rebuild`, `runs`, `implement`, `arch`, `hooks`, `blueprint`, `cli`, `machine` and `platform` under `scripts/sdd_amber/`.~~ | removed | — | review | D00132 |
| tech-7 | A skeleton of the blueprint for `init` lives in `templates/blueprint/`, never in a folder named `.amber`, and JSON Schemas live in `templates/schemas/`. | implemented | unreleased | test | — |
| tech-8 | ~~macOS, Linux, WSL and native Windows with Git Bash are supported and tested; native Windows without Git Bash is unsupported and harmless.~~ | removed | — | test | D00015, D00148 |
| tech-9 | Tests cover paths with spaces and non-ASCII characters. | implemented | unreleased | test | — |
| tech-10 | Python 3.9 syntax and library features are the upper bound for plugin code. | implemented | 0.1.0 | test | — |
| tech-11 | The plugin's tests are written with the standard `unittest` module and run by `python tests/run.py`, which writes a JUnit XML report to `tests/reports/junit.xml`. | implemented | 0.1.0 | test | D00017 |
| tech-12 | Test names carry the ID of the rule they verify in square brackets. | implemented | 0.1.0 | test | — |
| tech-13 | Tests for the command line, the hooks and the launcher need neither network nor a model. | implemented | unreleased | review | — |
| tech-14 | No skill or agent file contains a model name; models come from the configuration and are passed per agent call, and agent files declare `model: inherit`. | implemented | unreleased | test | D00021 |
| tech-15 | No skill uses `context: fork`, and no agent is asked to put a question to the user. | implemented | unreleased | test | D00022 |
| tech-16 | Every skill declares `allowed-tools: Bash(sdd-amber *)` and keeps its most important instructions first. | implemented | unreleased | test | — |
| tech-17 | Each `SKILL.md` has fewer than 200 lines, each agent prompt fewer than 150 lines, and the rulebook template fewer than 150 lines. | implemented | unreleased | test | — |
| tech-18 | Agent frontmatter contains only `name`, `description`, `tools`, `model` and `maxTurns`. | implemented | unreleased | test | — |
| tech-19 | Every agent ends with at most 15 lines: `RESULT: ok \| partial \| blocked`, files written, counts and open points. | implemented | unreleased | test | — |
| tech-20 | The plugin has no third-party dependency and no installation step, and only the `notify` module opens network connections. | implemented | 0.2.0 | test | D00132 |
| tech-21 | The module folder names are `init`, `presets`, `extract`, `inbox`, `audit`, `status`, `release`, `migrate`, `rebuild_config`, `rebuild`, `runs`, `implement`, `arch`, `checks`, `notify`, `hooks`, `blueprint`, `cli`, `machine` and `platform` under `scripts/sdd_amber/`. | implemented | 0.2.0 | review | D00132 |
| tech-22 | macOS, Linux, WSL and native Windows with Git Bash are supported, and behavior that differs between them (paths, letter case, launchers, line endings) has its own tests; native Windows without Git Bash is unsupported and harmless. | implemented | unreleased | test | D00148 |

## Current tools (replaceable)
- Python 3.9 or newer (standard library only) for the program, the hooks and the tests.
- POSIX shell and a `cmd.exe` batch file for the launcher.
- `unittest` as test framework with a JUnit XML report written by `tests/run.py`.
- The Claude Code plugin format (manifest, skills, agents, hooks, `bin/`).

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| tech-F1 | The scripts are Python 3.9+ with the standard library only. | implemented | unreleased | test | build-instructions-v2.md section 4.3 |
| tech-F2 | There is exactly one command-line program with subcommands, not many scripts. | implemented | unreleased | test | build-instructions-v2.md section 4.3 and 8 |
| tech-F3 | Supported platforms are macOS, Linux, WSL and Windows with Git Bash. | implemented | unreleased | review | build-instructions-v2.md section 0.3 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| tech-1, tech-2, tech-3, tech-4, tech-5, tech-6, tech-7 | One language and one program for all scripts and hooks keeps installation to zero and parsing in one place. | stated | D00013 |
| tech-8, tech-9, tech-10 | The plugin must run on every platform a Claude Code user is likely to have, with Windows through Git Bash. | stated | D00015 |
| tech-11, tech-12, tech-13 | Behavior tests need a runner that the plugin's own blueprint can read precisely. | stated | D00017 |
| tech-14, tech-15, tech-16, tech-17, tech-18, tech-19 | Model choice and the ban on questions in subagents are technical consequences of how Claude Code works. | stated | D00021 |
| tech-F1, tech-F2, tech-F3 | The language, the single program and the platforms are user mandates. | stated | D00013 |
| tech-20, tech-21 | Delivering changes needs the network; everything else stays offline and free of installation. | derived | D00132 |
| tech-22 | Users must be able to rely on the platform list, and it must not claim more than was checked. | derived | D00148 |

## Out of scope
Choice of editor, CI service and hosting.

## Open points
None.
