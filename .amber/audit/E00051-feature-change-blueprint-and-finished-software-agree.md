# E00051 – Blueprint and finished software agree

- Kind: feature-change
- Date: 2026-12-29
- Source: prompt
- Areas: api, extract, release, resolve, data, hooks, integrations, linting, operations, tech, docs
- Rules: api-F14, extract-F2, release-F3, resolve-68, data-99, hooks-74, integrations-30, linting-8, linting-9, operations-7, operations-8, tech-22, docs-23
- Decisions: D00140, D00141, D00142, D00143, D00144, D00145, D00146, D00147, D00148, D00149, D00150
- Comparison: —
- Relates to: E00015, E00003, E00007, E00004, E00013, E00016, E00014

## Summary
Statements of the first version that no longer fit are replaced, and every remaining one gets a proof: a test where a program decides, a named place where a model is instructed.

## Business reason
The project shall be finished, with a list of open rules that means something. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00051.R1 | Recorded calls of commands and skills match the shipped program. | see business reason | prompt | api-F14, extract-F2, release-F3 |
| E00051.R2 | Outdated statements about the inbox and about reasons are replaced by the current behavior. | see business reason | prompt | resolve-68, data-99 |
| E00051.R3 | Hook durations have limits that were measured on a real machine. | see business reason | prompt | hooks-74 |
| E00051.R4 | The accepted result of validating the repository is written down. | see business reason | prompt | integrations-30 |
| E00051.R5 | Style of the Python sources is verified by the normal suite and needs no further tool. | see business reason | prompt | linting-8, linting-9 |
| E00051.R6 | Each release states where the suite was run, and launchers survive a checkout on Windows. | see business reason | prompt | operations-7, operations-8 |
| E00051.R7 | The list of supported platforms claims no more than was checked. | see business reason | prompt | tech-22 |
| E00051.R8 | Examples in the integration pages are run by tests where a page describes a command or file. | see business reason | prompt | docs-23 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| api-F14 | The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status\|lines\|coverage`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `last-run`, `phase step`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `notify send\|status\|session`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|export\|import\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`. |
| extract-F2 | The skill is named `extract`, is started as `/sdd-amber:extract`, can be started only by the user, and accepts the optional arguments `[area] [--history]`. |
| release-F3 | The skill is named `release`, is started as `/sdd-amber:release`, can be started by the user and by the model, and accepts the optional arguments `[version] [--bump-files]`. |
| resolve-68 | Only `resolve` settles wishes, findings and questions of the inbox; other skills only add to it. A build run turns the notes its own agents wrote into decisions or one summary and archives only those. |
| data-99 | A reason that changes is edited in place and the change is recorded in the audit or a decision record; the reason of a removed rule stays in the table unchanged. |
| hooks-74 | Typical durations on a normal laptop are: under 200 ms without a blueprint, under 700 ms for the guard and the edit log without linting, and under 1.5 s for the stop check and the session line. |
| integrations-30 | A marketplace file in the same repository lists the plugin `sdd-amber` with the source `./`, and `claude plugin validate .` passes on the repository; the only accepted warning is the one about the root `CLAUDE.md`. |
| linting-8 | The test suite checks every Python file for valid syntax, unused imports, tabs, trailing blanks and a final line break; a finding fails the suite. |
| linting-9 | A third-party linter or formatter is allowed only as a development tool with its settings in the repository; running, testing and changing the plugin never needs one. |
| operations-7 | Before a release the test suite and `claude plugin validate .` pass on the machine of the release, and the testing documentation names the systems on which the suite was run. |
| operations-8 | The repository fixes the line endings of the launchers, so that a checkout with automatic conversion keeps them usable. |
| tech-22 | macOS, Linux, WSL and native Windows with Git Bash are supported, and behavior that differs between them (paths, letter case, launchers, line endings) has its own tests; native Windows without Git Bash is unsupported and harmless. |
| docs-23 | Integration pages that describe a command, a file or a scenario show a complete example with real input and output from the example project; the tests run the examples of the file pages, the coverage page and the example scripts against a copy of that project. |

## Assumptions
None.
