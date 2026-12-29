# Resolve

<!-- amber:area id=resolve -->

## Purpose
The skill `/sdd-amber:resolve` is the only place where inbox content is processed and archived. It takes over the user's wishes, decides findings and notes itself and writes them into specs and decisions, applies the few answers it needed, and clarifies features completely so that `implement` can build them without questions. This area also covers the inbox commands it drives.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| resolve-1 | At the start of every round, a pending `requests.md` is moved into a new inbox note `request-<date>-<n>.md` of source human and kind note with the text unchanged, and `requests.md` is reset to the template. | implemented | 0.1.0 | test | D00010 |
| resolve-2 | `requests.md` is pending when its content differs from the template after normalizing whitespace, and blank otherwise. | implemented | 0.1.0 | test | — |
| resolve-3 | Taking over a blank `requests.md` changes nothing, and a missing `requests.md` is recreated from the template. | implemented | 0.1.0 | test | — |
| resolve-4 | A blank `requests.md` does not make the inbox non-empty. | implemented | 0.1.0 | test | — |
| resolve-5 | One note that contains several features is split into one feature per group of related wishes, each with its own audit event. | implemented | unreleased | review | — |
| resolve-6 | ~~Only `resolve` processes and archives inbox content; other skills only add to it.~~ | removed | — | test | D00010, D00143 |
| resolve-7 | ~~Reading and writing of inbox content is done by a resolver agent, so the main conversation receives only short results.~~ | removed | — | test | D00139 |
| resolve-8 | Findings and notes are grouped by area and de-duplicated before they are settled. | implemented | unreleased | review | — |
| resolve-9 | New questions are written with a placeholder number and receive their final number from the command `inbox number` right after. | implemented | 0.1.0 | test | — |
| resolve-10 | Question numbers are unique for the whole lifetime of the blueprint and are never reused, also not after archiving. | implemented | 0.1.0 | test | — |
| resolve-11 | Question numbers are allocated only from the blueprint's question counter. | implemented | 0.1.0 | test | — |
| resolve-12 | ~~Items classified intended with evidence are bundled into one many-choice question per area, with one option per rule, all suggested; bundles of more than 26 rules are split.~~ | removed | — | test | D00129 |
| resolve-13 | ~~Rules that are not ticked in a bundle become individual questions in the next round.~~ | removed | — | test | D00129 |
| resolve-14 | ~~Individual questions are written only for unclear and suspicious items, contradictions between items, preset conflicts and human notes that leave something open.~~ | removed | — | test | D00129 |
| resolve-15 | One round writes at most 25 questions and the summary says how many remain in the inbox. | implemented | unreleased | review | — |
| resolve-16 | Clear human notes are applied in the same round without a question, with a decision record where a rule is removed or replaced. | implemented | unreleased | review | — |
| resolve-17 | ~~Where the interactive question tool is suitable the skill uses it for quick multiple-choice questions and writes the answers into `questions.md` itself; in a non-interactive run it reads the answers file.~~ | removed | — | test | D00111 |
| resolve-18 | Answered questions are applied per area: rules and their rationale entries are written, decisions are created through the command line, fixed requirements are marked and the overview is updated. | implemented | unreleased | review | — |
| resolve-19 | Rules for behavior that already exists (taken over from extraction) are written as implemented with the current project version as `Since` (`unreleased` while it is `0.0.0`), and all new rules otherwise as planned. | implemented | unreleased | review | — |
| resolve-20 | All rules for existing behavior taken over from extraction in one round are listed in one baseline event. | implemented | 0.1.0 | test | — |
| resolve-21 | After applying, the skill refreshes the indexes, validates the blueprint and archives the processed material. | implemented | unreleased | review | — |
| resolve-22 | Answered questions are removed from `questions.md` and moved to the archive; inbox files whose items are all resolved are moved to `inbox/archive/<date>/`; `questions.md` itself is archived when no question is left. | implemented | 0.1.0 | test | — |
| resolve-23 | Unanswered questions and questions answered with `skip` stay in `questions.md`. | implemented | 0.1.0 | test | — |
| resolve-24 | A question answered with `drop` discards its underlying items without changing the blueprint. | implemented | 0.1.0 | test | — |
| resolve-25 | Nothing in `inbox/archive/` is read by any skill, agent or script. | implemented | 0.1.0 | test | — |
| resolve-26 | Every request is turned into atomic requirements automatically and without asking the user: split, de-duplicated, rewritten in new words, classified and mapped to rules. | implemented | unreleased | review | D00035 |
| resolve-27 | Notes that describe the same feature become one feature before its requirements are derived. | implemented | unreleased | review | — |
| resolve-28 | A feature is applied only when every point of the readiness check is settled by the request, a default or an answer. | implemented | unreleased | review | D00036 |
| resolve-29 | The readiness check requires concrete expected results; named inputs and triggers; defined error and edge behavior; clear permissions and roles; clear interaction with existing rules; known effects on persisted data and contracts; a behavior test that can be written from the rule text alone; checked architecture triggers; and a recorded business reason. | implemented | unreleased | review | — |
| resolve-30 | Where a defensible default exists that does not change what the user asked for, it is written into the rules and listed under Readiness in the audit event, without a question. | implemented | unreleased | review | — |
| resolve-31 | ~~A question is always written when a wish allows several readings with different behavior, contradicts an existing rule, fixed requirement or user decision, changes persisted data or a contract incompatibly, or needs a literal wording that is missing.~~ | removed | — | test | D00110 |
| resolve-32 | All questions of one feature are written in the same round. | implemented | unreleased | review | — |
| resolve-33 | A feature without open questions is applied in the same round without any confirmation. | implemented | unreleased | review | D00035 |
| resolve-34 | When the project setting `confirmFeatures` is on, one many-choice question per feature with one option per drafted rule is written before the feature is applied. | implemented | unreleased | review | — |
| resolve-35 | A missing business reason is recorded as not stated and does not cause a question, unless the project setting `requireReasons` is on; then one question per feature asks for it. | implemented | unreleased | review | — |
| resolve-49 | ~~The resolver decides every open point that has a conventional or simplest reading and records the decision; it writes a question only for readings that differ clearly and cannot be ranked, contradictions with existing rules or user decisions, incompatible data changes, and literal wording only the user can give.~~ | removed | 0.1.0 | test | D00129 |
| resolve-50 | The skill never asks the user in the conversation and never calls the question tool; new questions are written to `questions.md`, and answers are read from there or from an optional answers file. | implemented | 0.1.0 | test | D00111 |
| resolve-36 | Every reason given in the source is written into the rationale of the affected specs in new words with its full substance. | implemented | unreleased | review | — |
| resolve-37 | Applying a feature writes its rules as planned, creates decision records where a choice was made and creates a feature event with a fresh summary; the user's wording is not copied. | implemented | 0.1.0 | test | — |
| resolve-38 | A note that changes an earlier feature produces a feature-change event that names the earlier event. | implemented | 0.1.0 | test | — |
| resolve-39 | When an architecture trigger applies, the architecture comparison runs during resolve, before anything is built. | implemented | unreleased | review | — |
| resolve-40 | Resolve builds nothing. | implemented | unreleased | review | — |
| resolve-41 | The answer command validates an answer against the question's kind and options, writes the answer line atomically and refreshes the inbox status; an unknown ID or invalid answer changes nothing and exits with code 1. | implemented | 0.1.0 | test | — |
| resolve-42 | One call of the answer command can answer several questions, including many-choice questions with several keys. | implemented | 0.1.0 | test | — |
| resolve-43 | The command to add a note from outside creates an inbox note with a correct header, uses `external` as source unless another is given, and returns the note's reference. | implemented | 0.1.0 | test | — |
| resolve-44 | The inbox status command exits with 0 when the inbox is empty or idle, 10 when the user has to answer questions, 11 when `resolve` should run, and 2 when it could not run. | implemented | 0.1.0 | test | — |
| resolve-45 | The archive command moves given files to `inbox/archive/<date>/` and moves answered questions out of `questions.md`. | implemented | 0.1.0 | test | — |
| resolve-46 | Skills ask at most 4 questions per call with 2 to 4 options, headers of at most 12 characters and labels of one to five words, and show longer lists as numbered text. | implemented | unreleased | review | D00043 |
| resolve-47 | A skill never calls the question tool when an answers file is given or the run is headless. | implemented | unreleased | review | D00043 |
| resolve-48 | A refusal of the permission to run `sdd-amber` is reported as an operator error with a clear message. | implemented | unreleased | review | D00050 |
| resolve-51 | Findings from an extraction never lead to a question, also not when they are unclear, suspicious, contradictory or incomplete; the resolver settles every finding itself. | implemented | 0.1.0 | test | D00129 |
| resolve-52 | A finding is settled in this order: the user's own instruction from the session history decides, the later one when two differ; otherwise what the software does today is kept; only an evident defect is replaced by the conventional correct behavior, and a detail without meaning for the user is left out of the rules. | implemented | 0.1.0 | test | D00129 |
| resolve-53 | A rule settled from a finding that differs from what the software does today is written as planned and belongs to a feature event, so that `implement` corrects the software. | implemented | 0.1.0 | test | D00129 |
| resolve-54 | The resolver also decides every open point of other inbox content; a newer wish of the user replaces older rules and decisions, a finding without a user behind it never does, and stored data and contracts get a compatible solution or one with a migration. A question is written only for a fact or a literal text that nobody but the user can know and that has no usable stand-in, or when a project setting asks for a confirmation or a reason. | implemented | 0.1.0 | test | D00129 |
| resolve-55 | A choice between solutions with structural consequences that the resolver cannot rank itself goes to the architecture comparison and not to the user, also when no architecture trigger applies. | implemented | 0.1.0 | test | D00129 |
| resolve-56 | The choices made while settling an extraction are recorded in a decision of origin AI, and the summary names the ones that change the software and says that a note in `requests.md` changes any of them. | implemented | 0.1.0 | test | D00129 |
| resolve-57 | When the project switches it on, the open questions are also kept in `.amber/inbox/request.json`, which is rewritten whenever the inbox status is rewritten; it is off by default. | implemented | 0.2.0 | test | D00135 |
| resolve-58 | Each question in that file has one fixed form: ID, area, type (`single-choice`, `multiple-choice` or `text`), title, context, options with key, label and suggestion, the accepted kinds of answer, the answer, its state and an error. | implemented | 0.2.0 | test | D00135 |
| resolve-59 | Another system answers by filling the answer of a question in that file and adds wishes to its request list; the take-over at the start of `resolve` transfers valid answers to `questions.md` and wishes into notes, in addition to `requests.md`. | implemented | 0.2.0 | test | D00135 |
| resolve-60 | An invalid answer or wish in that file is not transferred, stays in the file with an error text and does not stop the others. | implemented | 0.2.0 | test | D00135 |
| resolve-61 | Answers and wishes that were not taken over yet survive a rewrite of the file, and an answer that already stands in `questions.md` is not replaced by the file. | implemented | 0.2.0 | test | D00135 |
| resolve-62 | Every content line of a wish is matched by at least one requirement of an audit event or by a stated reason why it needs none; front matter, comments, separators and headings with text below them are no content. | implemented | 0.2.0 | test | D00139 |
| resolve-63 | Before a wish leaves the inbox, a fresh reviewer that did not write the requirements compares every content line with the requirements and rules made from it; its verdict per line is met, missing, different or unsure, and only met settles the line. | implemented | 0.2.0 | test | D00139 |
| resolve-64 | The archive command refuses a wish with unsettled lines and names them; only the user can accept the gaps with an option, and accepted lines are recorded. | implemented | 0.2.0 | test | D00139 |
| resolve-65 | Lines the reviewer rejects are corrected once and checked again; what is still rejected becomes a question to the user and the wish stays in the inbox. | implemented | 0.2.0 | test | D00139 |
| resolve-66 | Lines are checked only in notes from people and other systems, and the project setting `resolve.wishCheck` (on by default) switches the check off. | implemented | 0.2.0 | test | D00139 |
| resolve-67 | Inbox content is read and written by a resolver agent and read by the reviewer that compares a wish with its requirements, so the main conversation receives only short results. | implemented | 0.2.0 | test | D00139 |
| resolve-68 | Only `resolve` settles wishes, findings and questions of the inbox; other skills only add to it. A build run turns the notes its own agents wrote into decisions or one summary and archives only those. | implemented | unreleased | test | D00143 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| resolve-F1 | The skill is named `resolve`, is started as `/sdd-amber:resolve`, may also be started by the model, and takes no argument hint. | implemented | unreleased | test | build-instructions-v2.md section 5.0 and 5.4 |
| resolve-F2 | Clarifying a feature happens only in `resolve`; `implement` never asks a question. | implemented | unreleased | review | build-instructions-v2.md section 5.4 and 5.12 |
| resolve-F3 | Features that need no question are applied without confirmation (least human interaction), unless the project turned confirmation on. | implemented | unreleased | review | build-instructions-v2.md section 5.4 |
| resolve-F4 | The file for other systems is named `request.json` and is switched on in `amber.json`. | implemented | 0.2.0 | test | user request 2026-12-29 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| resolve-1, resolve-2, resolve-3, resolve-4, resolve-5 | The user should always know where new wishes go, and may keep writing while earlier questions are open. | stated | D00010 |
| resolve-6, resolve-7, resolve-8, resolve-9, resolve-10, resolve-11 | Uncertain points must reach a human, and a large inbox must not enter the main context. | stated | D00010 |
| resolve-12, resolve-13, resolve-14, resolve-15, resolve-16, resolve-17 | Extraction can produce hundreds of items and the human workload must stay bounded. | stated | D00010 |
| resolve-18, resolve-19, resolve-20, resolve-21, resolve-22, resolve-23, resolve-24, resolve-25 | Answers must become specs without losing meaning, and processed material must leave the inbox. | stated | D00010 |
| resolve-26, resolve-27, resolve-28, resolve-29, resolve-30, resolve-31, resolve-32, resolve-33, resolve-34, resolve-35, resolve-36, resolve-37, resolve-38, resolve-39, resolve-40 | Clarifying a feature in one place settles everything before building, so that no dialog is needed during a build run. | stated | D00036 |
| resolve-41, resolve-42, resolve-43, resolve-44, resolve-45 | Other systems and the user must be able to answer questions and add wishes reliably, without editing Markdown. | stated | D00039 |
| resolve-46, resolve-47, resolve-48 | The question tool has hard limits and the skills' command permission does not last across turns. | stated | D00043 |
| resolve-F1, resolve-F2, resolve-F3 | Skill name and the rule that building never asks questions are user mandates. | stated | D00036 |
| resolve-49 | The user wants few questions and good solutions found by the tool itself. | stated | D00110 |
| resolve-50 | The inbox is the dialog; the user does not want to be interrupted during a run. | stated | D00111 |
| resolve-51, resolve-52, resolve-53, resolve-54, resolve-55, resolve-56 | The user trusts the model's choices, accepts an imperfect spec and corrects single points later through a new note; a long list of questions after an extraction has no value for them. | stated | D00129 |
| resolve-57, resolve-58, resolve-59, resolve-60, resolve-61, resolve-F4 | A web front end must be able to show the open points, as a selection or as a text field, and send the answers back. | stated | D00135 |
| resolve-62, resolve-63, resolve-64, resolve-65, resolve-66, resolve-67 | The user wants to rely on it that every wish is built and proven, with as little checking of their own as possible and without long runs. | stated | D00139 |
| resolve-68 | A wish must never disappear from the inbox without having been processed. | derived | D00143 |

## Out of scope
Building anything (that is `implement`), extracting from code (that is `extract`), and writing the audit event format itself (see `data`).

## Open points
None.
