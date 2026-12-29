# Documentation rules

<!-- amber:layer id=docs -->

## Purpose
Rules for how the plugin's documentation is structured. The documentation itself lives in `docs/` and is an output, never a source. The rules follow the built-in preset `docs-split`, extended by a third folder `docs/integration/`.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| docs-1 | Documentation lives in `docs/`, split into `docs/user/` (how to use it), `docs/developer/` (how to extend it) and `docs/integration/` (how other systems control it). | implemented | 0.2.0 | review | D00058 |
| docs-2 | Each of the three folders has an `index.md` that lists all its documents with one-line descriptions. | implemented | 0.2.0 | test | D00058 |
| docs-3 | ~~The root `README.md` is short: what the plugin is and which problem it solves, requirements, installation, a short quick start for a new and for an existing project, the skills with one line each, and links into the three indexes.~~ | removed | — | review | D00125 |
| docs-4 | Documentation is an output: user documentation derives from `behavior/`, developer documentation from `layers/tech` and the code, integration documentation from `behavior/api`, and all are updated whenever behavior or architecture changes. | implemented | 0.2.0 | review | — |
| docs-5 | The user documentation is written for someone who has never heard of spec-driven development and uses the example project throughout. | implemented | 0.2.0 | review | — |
| docs-6 | ~~Every integration page has at least one small, complete example with real input and output from the example project, and the example scripts are run by the tests against a copy of that project.~~ | removed | — | test | D00147 |
| docs-7 | The developer documentation includes the verified platform facts with the date and the Claude Code version checked, the exact file formats and format versioning, the guard policies and their limits, and the rebuild state machine. | implemented | 0.2.0 | review | — |
| docs-8 | `README.md` and the user documentation state that the plugin targets Claude Code (command line, IDE extensions and Agent SDK) and is not installable on Claude.ai or Cowork. | implemented | 0.2.0 | review | D00056 |
| docs-9 | `README.md` and `docs/user/configuration.md` state the minimum Claude Code version 2.1.353 and the Python 3.9 requirement. | implemented | 0.2.0 | review | D00045 |
| docs-10 | ~~The troubleshooting page explains the Git Bash requirement on Windows, missing Python, untrusted commands, a blocked rebuild and the hook switches.~~ | removed | — | test | D00138 |
| docs-11 | ~~The configuration page explains the permanent permission rule `Bash(sdd-amber *)`, command trust, test reports, model overrides and the retention setting for session history.~~ | removed | — | test | D00138 |
| docs-12 | The user documentation contains the lifecycle diagram and the decision table 'which skill when'. | implemented | 0.2.0 | review | — |
| docs-13 | The reference integration's README lists what was verified and when, under 'Verified on <date>'. | implemented | 0.2.0 | review | — |
| docs-14 | ~~Documentation uses ASCII diagrams and concrete examples and keeps sentences short.~~ | removed | — | review | D00128 |
| docs-15 | The changelog is produced by the release skill and is never a source. | implemented | 0.2.0 | review | D00004 |
| docs-16 | The root `README.md` is short: what the plugin is and which problem it solves, requirements, installation, a short quick start for a new project, an existing project and a rebuild, the skills a user has to type with one line each, one sentence on the skills that run by themselves, and links into the three indexes. | implemented | 0.1.0 | review | D00125 |
| docs-17 | Documentation keeps sentences short and uses concrete examples; flows with phases, loops or skills that start each other are shown as Mermaid flowcharts, while folder trees and data layouts stay plain text. | implemented | 0.1.0 | review | D00128 |
| docs-18 | In the root `README.md` the quick starts for a new and for an existing project each have a left-to-right Mermaid diagram of their steps. | implemented | 0.1.0 | test | D00128 |
| docs-19 | The integration documentation has a page that shows how another system finds out which requirements are covered by rules, built and proven by tests. | implemented | 0.1.0 | test | — |
| docs-20 | The quick start for a rebuild in the root `README.md` has a left-to-right Mermaid diagram too, and all diagrams name skills by their short name, for example `init`, without the prefix `/sdd-amber:`. | implemented | 0.1.0 | test | D00128 |
| docs-21 | The troubleshooting page explains the Git Bash requirement on Windows, missing Python, a blocked rebuild and the hook switches. | implemented | 0.2.0 | test | D00138 |
| docs-22 | The configuration page explains the permanent permission rule `Bash(sdd-amber *)`, who may change the project commands, test reports, model overrides and the retention setting for session history. | implemented | 0.2.0 | test | D00138 |
| docs-23 | Integration pages that describe a command, a file or a scenario show a complete example with real input and output from the example project; the tests run the examples of the file pages, the coverage page and the example scripts against a copy of that project. | implemented | 0.2.0 | test | D00147 |
| docs-24 | The user documentation shows in a table what `implement` does with waiting wishes in each case, and the quick start of the `README.md` shows the short way with `implement` alone. | implemented | 0.3.0 | review | D00153 |

## Current tools (replaceable)
- Markdown files in `docs/user/`, `docs/developer/` and `docs/integration/`.
- Example scripts in POSIX shell with `jq` and in Python (standard library only) under `examples/integration/`.

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| docs-1, docs-2, docs-3, docs-4, docs-5, docs-6, docs-7 | People who use, extend and integrate the plugin need three different kinds of documentation, each with a short entry page. | stated | D00058 |
| docs-8, docs-9, docs-10, docs-11, docs-12, docs-13 | Readers must learn the requirements and limits before they fail. | stated | D00056 |
| docs-14, docs-15, docs-17 | The documentation must use one style so that it is quickly readable. | derived | D00058 |
| docs-16 | Internally started skills in the README distract users from the commands they need. | stated | D00125 |
| docs-17, docs-18, docs-19, docs-20 | not stated | not stated | — |
| docs-21, docs-22 | Only trusted code owners change the settings, so a second confirmation of a reviewed change adds work without protection. | stated | D00138 |
| docs-23 | A copied example must work, otherwise readers lose trust in the page. | derived | D00147 |
| docs-24 | New users should find the shortest way first and know when to use the longer one. | derived | D00153 |

## Out of scope
Marketing pages and translations.

## Open points
None.
