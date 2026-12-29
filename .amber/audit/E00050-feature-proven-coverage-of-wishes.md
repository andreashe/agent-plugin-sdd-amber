# E00050 – Proven coverage of wishes

- Kind: feature
- Date: 2026-12-29
- Source: prompt
- Areas: resolve, implement, release, data, api, status
- Rules: resolve-62, resolve-63, resolve-64, resolve-65, resolve-66, resolve-67, implement-30, implement-31, implement-32, implement-33, implement-34, implement-35, release-18, release-19, data-97, data-98, api-78, api-79, api-80, api-81, status-36, api-F13
- Decisions: D00139
- Comparison: —
- Relates to: —

## Summary
The plugin itself ensures that wishes are completely recorded, built and shown to be fulfilled before a version is published.

## Business reason
The user wants to rely on complete results without checking every step. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00050.R1 | No sentence of a wish gets lost between the inbox and the rules. | see business reason | prompt | resolve-62, resolve-64, resolve-65, resolve-66, api-80 |
| E00050.R2 | An agent other than the author compares wishes and finished rules and shows where each rule is fulfilled. | see business reason | prompt | resolve-63, resolve-67, implement-30, implement-32, data-97, data-98, api-81 |
| E00050.R3 | A version is published only when each expectation behind its features is demonstrably fulfilled, unless a person decides otherwise. | see business reason | prompt | release-18, release-19, api-78, api-79, api-F13, status-36 |
| E00050.R4 | A review looks only at what the current run added or touched. | see business reason | prompt | implement-30, implement-31 |
| E00050.R5 | Existing tests count as proof without further examination. | see business reason | prompt | api-79, implement-33 |
| E00050.R6 | A project can switch on an additional examination of its tests in the settings. | see business reason | prompt | implement-33, implement-34, implement-35 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| resolve-62 | Every content line of a wish is matched by at least one requirement of an audit event or by a stated reason why it needs none; front matter, comments, separators and headings with text below them are no content. |
| resolve-63 | Before a wish leaves the inbox, a fresh reviewer that did not write the requirements compares every content line with the requirements and rules made from it; its verdict per line is met, missing, different or unsure, and only met settles the line. |
| resolve-64 | The archive command refuses a wish with unsettled lines and names them; only the user can accept the gaps with an option, and accepted lines are recorded. |
| resolve-65 | Lines the reviewer rejects are corrected once and checked again; what is still rejected becomes a question to the user and the wish stays in the inbox. |
| resolve-66 | Lines are checked only in notes from people and other systems, and the project setting `resolve.wishCheck` (on by default) switches the check off. |
| resolve-67 | Inbox content is read and written by a resolver agent and read by the reviewer that compares a wish with its requirements, so the main conversation receives only short results. |
| implement-30 | The reviewer of the review loop gives a verdict (met, not-met or unsure) for every rule the run built or has to confirm by review, and for no other rule; met names at least one place (file and lines). The gate refuses a missing verdict, a place that does not exist and a not-met without a finding. |
| implement-31 | A later review round asks again only for rules that were not met, that a fixed finding names, or whose named place changed. |
| implement-32 | While the review loop is on, the planned rules verified by review (of areas of ready features and of all layers) are given to the reviewer; when the run ends, those with the verdict met and without an open finding are set to implemented, the others stay planned. |
| implement-33 | The test strength check is off by default and is switched on with `implement.testStrength.enabled`; it changes the lines the reviewer named for a rule in a temporary copy of the project and expects a tagged test of that rule to fail; the project itself is never changed. |
| implement-34 | A rule whose tests notice none of the tried changes goes once to the test writer, who adds a test, and is checked again; a rule that stays weak is recorded with the open findings of the run. |
| implement-35 | The strength check ends after a configured time (5 minutes by default) and names the rules it did not reach; when the tests do not run in the copy or do not use its code, it reports that it could not be performed. It never blocks a run. |
| release-18 | A release stops and names the open requirements when a feature with rules in this release has a requirement that is not proven; features without rules in this release do not matter. |
| release-19 | The user can accept named open requirements for a release with an option, which is recorded; the project setting `release.requireCoverage` (on by default) switches the stop off. No skill accepts a gap by itself. |
| data-97 | The file `.amber/audit/evidence.json`, written only by the command line, holds per rule the reviewer's verdict with file, lines and a hash of these lines, the archived wishes with accepted lines, and the accepted open requirements; it contains no timestamps and no user wording. |
| data-98 | A named place counts as outdated when its lines no longer stand anywhere in that file; moving them inside the file does not outdate it. |
| api-78 | `audit coverage` lists for every requirement of the features in the next release whether it is proven and otherwise why not; with `--all` for all features, with `--run-tests` including failing tests. It exits with 0 when everything is proven and with 1 otherwise. |
| api-79 | A requirement is proven when each of its rules is built and, for a rule verified by test, has a tagged test, or, for a rule verified by review, has a current place named as evidence, and when no reviewer verdict or strength check speaks against it. |
| api-80 | `audit lines <inbox file>` lists every content line of a wish with its requirements, reason and verdict, by number and without the text; `--settle` records the reason for lines that need no requirement. |
| api-81 | A rule verified by review is promoted only with the option `--reviewed` and at least one existing place given with `--evidence`; for a rule that is built already the same call renews its evidence. |
| status-36 | The status shows how many requirements of the features in the next release are proven and names the open ones. |
| api-F13 | The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status\|lines\|coverage`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `notify send\|status\|session`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|export\|import\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`. |

## Assumptions
None.
