# E00047 – Push changed documents and exchange questions as JSON

- Kind: feature
- Date: 2026-12-29
- Source: prompt
- Areas: notify, resolve, api, data, tech
- Rules: notify-1, notify-2, notify-3, notify-4, notify-5, notify-6, notify-7, notify-8, notify-9, notify-10, notify-11, notify-12, notify-13, notify-F1, notify-F2, notify-F3, notify-F4, resolve-57, resolve-58, resolve-59, resolve-60, resolve-61, resolve-F4, api-70, api-71, api-72, api-73, api-F10, data-95, data-96, tech-20, tech-21
- Decisions: D00132, D00133, D00134, D00135
- Comparison: —
- Relates to: —

## Summary
Generated documents are delivered to configured external receivers on change, and open questions can be shown and answered by a front end through one JSON file.

## Business reason
External systems around a hosted agent must follow a project live and let their users answer its questions. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00047.R1 | Any number of receivers can be configured per project, each with an on/off switch and its own selection of documents. | see business reason | prompt | notify-1, notify-6 |
| E00047.R2 | Queues (SQS), streams (Kinesis), brokers (Amazon MQ) and web services are possible receivers. | see business reason | prompt | notify-F1, notify-12, notify-10 |
| E00047.R3 | A receiver can depend on environment variables, so that it is used only in the hosted agent or only on a developer machine. | see business reason | prompt | notify-3 |
| E00047.R4 | Every modification of a generated document reaches the active receivers. | see business reason | prompt | notify-2, notify-5, notify-13 |
| E00047.R5 | Deliveries share one extensible wrapper that carries session, time and a list of typed messages. | see business reason | prompt | notify-F2, notify-9 |
| E00047.R6 | Web services are addressed per session and document. | see business reason | prompt | notify-F4 |
| E00047.R7 | The hosted agent stores the session it was called with in a local file outside version control, and every delivery uses it. | see business reason | prompt | notify-F3, notify-7, api-72 |
| E00047.R8 | Open questions are optionally available as a JSON file from which a front end can build selections and text fields. | see business reason | prompt | resolve-57, resolve-58, resolve-F4, data-96 |
| E00047.R9 | The resolve skill accepts that file as an input next to the Markdown request file. | see business reason | prompt | resolve-59, resolve-60, resolve-61 |
| E00047.R10 | The hosted-agent example demonstrates how replies to those questions are written back and processed. | see business reason | prompt | api-73 |
| E00047.R11 | Project data leaves the machine only after the user agreed, and no secret is kept in the settings. | see business reason | prompt | notify-4, notify-8, api-71, api-70, tech-20, tech-21 |
| E00047.R12 | Operators can trigger, preview and inspect deliveries by command. | see business reason | prompt | notify-11, api-F10, data-95 |

## Readiness
Path A, checked by Claude. Defaults taken: the JSON file lies in the inbox folder because that is where the questions are; a target is off unless switched on; a receiver gets the latest state, not every intermediate one.

## Derived rules
| Rule | Text when recorded |
|---|---|
| notify-1 | A project lists any number of notification targets in its settings; each target has a unique name, a kind, a switch that is off when it is missing, and a list of the document kinds it receives. |
| notify-2 | After every command and every hook that can change a generated document, each active target receives the documents of its list whose content differs from the last delivery to that target; a new generation time alone is no difference, and states that existed only within one command are not delivered. |
| notify-3 | A target can name environment conditions: it is active only when every listed variable has the given value, one of the given values or, for `*`, any value; exclusion conditions switch it off in the same way. |
| notify-4 | Nothing is delivered until the user has confirmed the switched-on targets with the trust command, and a later change to a switched-on target needs a new confirmation. |
| notify-5 | A failed delivery never changes the output or the exit code of the command, is recorded locally without secrets, and is repeated by later commands after a waiting time that grows up to five minutes. |
| notify-6 | The document kinds are `status`, `progress`, `audit`, `request`, `inbox`, `last-run`, `run-state` and `log`; of the change log only the lines not yet delivered are sent. |
| notify-7 | Every delivery names the runtime session, or `null` when none is recorded, and a new session or a changed connection makes a target receive every document again. |
| notify-8 | Connection values can refer to environment variables as `${NAME}`; a password written directly into the settings is a validation error, and a missing variable is a failed delivery. |
| notify-9 | Queues, streams and brokers receive all changed documents of one moment in one message, a web service receives one request per document. |
| notify-10 | A message above the size limit of its target is split into one message per document, and a document that is too large on its own is announced without its content, with its size and its file. |
| notify-11 | One command delivers all documents again at once or only shows what would be delivered, one shows for every target whether it is active and how the last delivery went, and one records the runtime session. |
| notify-12 | Access to AWS comes from the environment, the container's or machine's role or a locally configured AWS profile, and is never written to a file. |
| notify-13 | A delivery has a time limit per target, and hooks spend at most three seconds on deliveries. |
| notify-F1 | The kinds of target are an AWS SQS queue, an AWS Kinesis stream, an Amazon MQ broker and a REST endpoint over HTTP or HTTPS. |
| notify-F2 | The message wrapper is `{"type": "amber", "version": 1, "runtimeSessionId", "time", "messages": [{"type", "time", "content"}]}`, and more message types can be added to `messages` later. |
| notify-F3 | The runtime session is stored in `.amber/runtime-session-id`, which git ignores. |
| notify-F4 | The address of a REST request contains the runtime session and the kind of document. |
| resolve-57 | When the project switches it on, the open questions are also kept in `.amber/inbox/request.json`, which is rewritten whenever the inbox status is rewritten; it is off by default. |
| resolve-58 | Each question in that file has one fixed form: ID, area, type (`single-choice`, `multiple-choice` or `text`), title, context, options with key, label and suggestion, the accepted kinds of answer, the answer, its state and an error. |
| resolve-59 | Another system answers by filling the answer of a question in that file and adds wishes to its request list; the take-over at the start of `resolve` transfers valid answers to `questions.md` and wishes into notes, in addition to `requests.md`. |
| resolve-60 | An invalid answer or wish in that file is not transferred, stays in the file with an error text and does not stop the others. |
| resolve-61 | Answers and wishes that were not taken over yet survive a rewrite of the file, and an answer that already stands in `questions.md` is not replaced by the file. |
| resolve-F4 | The file for other systems is named `request.json` and is switched on in `amber.json`. |
| api-70 | No subcommand performs a git write operation, and only the delivery of notifications uses the network. |
| api-71 | The five project commands (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) are executed only when the SHA-256 hash of their canonical JSON, together with the switched-on notification targets when there are any, equals the hash stored in `.amber/.state/trust.json`. |
| api-72 | The reference integration records the runtime session it is called with before it does anything else in the project, and its client can end that session. |
| api-73 | The reference integration offers the questions of `request.json` and accepts answers and wishes for them: it writes them into the file first and then runs the take-over. |
| api-F10 | The subcommands are exactly: `preflight`, `init-blueprint`, `area add`, `layer add`, `detect`, `trust`, `validate`, `index`, `get`, `export`, `status`, `audit new\|show\|status`, `decision new\|show\|renumber`, `rules promote`, `inbox status\|answer\|add\|number\|take-requests\|archive`, `inventory`, `history-extract`, `presets list\|install`, `changelog`, `migrate`, `progress`, `fingerprint`, `api-diff`, `golden`, `lock-tests`, `notify send\|status\|session`, `arch new\|metrics\|score\|record\|status`, `implement start\|next\|advance\|status\|pause\|resume\|abort`, `rebuild config\|export\|import\|next\|advance\|status\|pause\|resume\|clean` and `hook session-start\|pre-tool\|post-edit\|stop`. |
| data-95 | `amber.json` has the keys in the order formatVersion, projectVersion, layers, areaPaths, testPaths, testCommand, testReport, testRuleTagPattern, models, architecture, lintOnEdit, lintRules, lintCheckCommand, goldenCommand, apiExportCommand, presetSources, installedPresets, hooks, extract, rebuild, implement, resolve, inbox, notifications and counters. |
| data-96 | The blueprint's `.gitignore` consists of exactly the six lines `.state/`, `status.json`, `progress.json`, `inbox/status.json`, `inbox/request.json` and `runtime-session-id`; an older blueprint gets a missing line when the file concerned is first written. |
| tech-20 | The plugin has no third-party dependency and no installation step, and only the `notify` module opens network connections. |
| tech-21 | The module folder names are `init`, `presets`, `extract`, `inbox`, `audit`, `status`, `review`, `release`, `migrate`, `rebuild_config`, `rebuild`, `runs`, `implement`, `arch`, `notify`, `hooks`, `blueprint`, `cli`, `machine` and `platform` under `scripts/sdd_amber/`. |

## Assumptions
None.
