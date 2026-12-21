# E00004 – Build the resolve area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: resolve
- Rules: resolve-1, resolve-2, resolve-3, resolve-4, resolve-5, resolve-6, resolve-7, resolve-8, resolve-9, resolve-10, resolve-11, resolve-12, resolve-13, resolve-14, resolve-15, resolve-16, resolve-17, resolve-18, resolve-19, resolve-20, resolve-21, resolve-22, resolve-23, resolve-24, resolve-25, resolve-26, resolve-27, resolve-28, resolve-29, resolve-30, resolve-31, resolve-32, resolve-33, resolve-34, resolve-35, resolve-36, resolve-37, resolve-38, resolve-39, resolve-40, resolve-41, resolve-42, resolve-43, resolve-44, resolve-45, resolve-46, resolve-47, resolve-48
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the resolve area of the plugin: the skill `/sdd-amber:resolve` is the only place where inbox content is processed and archived.

## Business reason
The user should always know where new wishes go, and may keep writing while earlier questions are open. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00004.R1 | At the start of every round, a pending `requests.md` is moved into a new inbox note `request-<date>-<n>.md` of source human and kind note with the text unchanged, and `requests.md` is reset to the template. | see business reason | prompt | resolve-1 |
| E00004.R2 | `requests.md` is pending when its content differs from the template after normalizing whitespace, and blank otherwise. | see business reason | prompt | resolve-2 |
| E00004.R3 | Taking over a blank `requests.md` changes nothing, and a missing `requests.md` is recreated from the template. | see business reason | prompt | resolve-3 |
| E00004.R4 | A blank `requests.md` does not make the inbox non-empty. | see business reason | prompt | resolve-4 |
| E00004.R5 | One note that contains several features is split into one feature per group of related wishes, each with its own audit event. | see business reason | prompt | resolve-5 |
| E00004.R6 | Only `resolve` processes and archives inbox content; other skills only add to it. | see business reason | prompt | resolve-6 |
| E00004.R7 | Reading and writing of inbox content is done by a resolver agent, so the main conversation receives only short results. | see business reason | prompt | resolve-7 |
| E00004.R8 | Findings and notes are grouped by area and de-duplicated before questions are written. | see business reason | prompt | resolve-8 |
| E00004.R9 | New questions are written with a placeholder number and receive their final number from the command `inbox number` right after. | see business reason | prompt | resolve-9 |
| E00004.R10 | Question numbers are unique for the whole lifetime of the blueprint and are never reused, also not after archiving. | see business reason | prompt | resolve-10 |
| E00004.R11 | Question numbers are allocated only from the blueprint's question counter. | see business reason | prompt | resolve-11 |
| E00004.R12 | Items classified intended with evidence are bundled into one many-choice question per area, with one option per rule, all suggested; bundles of more than 26 rules are split. | see business reason | prompt | resolve-12 |
| E00004.R13 | Rules that are not ticked in a bundle become individual questions in the next round. | see business reason | prompt | resolve-13 |
| E00004.R14 | Individual questions are written only for unclear and suspicious items, contradictions between items, preset conflicts and human notes that leave something open. | see business reason | prompt | resolve-14 |
| E00004.R15 | One round writes at most 25 questions and the summary says how many remain in the inbox. | see business reason | prompt | resolve-15 |
| E00004.R16 | Clear human notes are applied in the same round without a question, with a decision record where a rule is removed or replaced. | see business reason | prompt | resolve-16 |
| E00004.R17 | Where the interactive question tool is suitable the skill uses it for quick multiple-choice questions and writes the answers into `questions.md` itself; in a non-interactive run it reads the answers file. | see business reason | prompt | resolve-17 |
| E00004.R18 | Answered questions are applied per area: rules and their rationale entries are written, decisions are created through the command line, fixed requirements are marked and the overview is updated. | see business reason | prompt | resolve-18 |
| E00004.R19 | Rules for behavior that already exists (confirmed items from extraction) are written as implemented with the current project version as `Since` (`unreleased` while it is `0.0.0`), and all new rules otherwise as planned. | see business reason | prompt | resolve-19 |
| E00004.R20 | All rules confirmed from extraction in one round are listed in one baseline event. | see business reason | prompt | resolve-20 |
| E00004.R21 | After applying, the skill refreshes the indexes, validates the blueprint and archives the processed material. | see business reason | prompt | resolve-21 |
| E00004.R22 | Answered questions are removed from `questions.md` and moved to the archive; inbox files whose items are all resolved are moved to `inbox/archive/<date>/`; `questions.md` itself is archived when no question is left. | see business reason | prompt | resolve-22 |
| E00004.R23 | Unanswered questions and questions answered with `skip` stay in `questions.md`. | see business reason | prompt | resolve-23 |
| E00004.R24 | A question answered with `drop` discards its underlying items without changing the blueprint. | see business reason | prompt | resolve-24 |
| E00004.R25 | Nothing in `inbox/archive/` is read by any skill, agent or script. | see business reason | prompt | resolve-25 |
| E00004.R26 | Every request is turned into atomic requirements automatically and without asking the user: split, de-duplicated, rewritten in new words, classified and mapped to rules. | see business reason | prompt | resolve-26 |
| E00004.R27 | Notes that describe the same feature become one feature before its requirements are derived. | see business reason | prompt | resolve-27 |
| E00004.R28 | A feature is applied only when every point of the readiness check is settled by the request, a default or an answer. | see business reason | prompt | resolve-28 |
| E00004.R29 | The readiness check requires concrete expected results; named inputs and triggers; defined error and edge behavior; clear permissions and roles; clear interaction with existing rules; known effects on persisted data and contracts; a behavior test that can be written from the rule text alone; checked architecture triggers; and a recorded business reason. | see business reason | prompt | resolve-29 |
| E00004.R30 | Where a defensible default exists that does not change what the user asked for, it is written into the rules and listed under Readiness in the audit event, without a question. | see business reason | prompt | resolve-30 |
| E00004.R31 | A question is always written when a wish allows several readings with different behavior, contradicts an existing rule, fixed requirement or user decision, changes persisted data or a contract incompatibly, or needs a literal wording that is missing. | see business reason | prompt | resolve-31 |
| E00004.R32 | All questions of one feature are written in the same round. | see business reason | prompt | resolve-32 |
| E00004.R33 | A feature without open questions is applied in the same round without any confirmation. | see business reason | prompt | resolve-33 |
| E00004.R34 | When the project setting `confirmFeatures` is on, one many-choice question per feature with one option per drafted rule is written before the feature is applied. | see business reason | prompt | resolve-34 |
| E00004.R35 | A missing business reason is recorded as not stated and does not cause a question, unless the project setting `requireReasons` is on; then one question per feature asks for it. | see business reason | prompt | resolve-35 |
| E00004.R36 | Every reason given in the source is written into the rationale of the affected specs in new words with its full substance. | see business reason | prompt | resolve-36 |
| E00004.R37 | Applying a feature writes its rules as planned, creates decision records where a choice was made and creates a feature event with a fresh summary; the user's wording is not copied. | see business reason | prompt | resolve-37 |
| E00004.R38 | A note that changes an earlier feature produces a feature-change event that names the earlier event. | see business reason | prompt | resolve-38 |
| E00004.R39 | When an architecture trigger applies, the architecture comparison runs during resolve, before anything is built. | see business reason | prompt | resolve-39 |
| E00004.R40 | Resolve builds nothing. | see business reason | prompt | resolve-40 |
| E00004.R41 | The answer command validates an answer against the question's kind and options, writes the answer line atomically and refreshes the inbox status; an unknown ID or invalid answer changes nothing and exits with code 1. | see business reason | prompt | resolve-41 |
| E00004.R42 | One call of the answer command can answer several questions, including many-choice questions with several keys. | see business reason | prompt | resolve-42 |
| E00004.R43 | The command to add a note from outside creates an inbox note with a correct header, uses `external` as source unless another is given, and returns the note's reference. | see business reason | prompt | resolve-43 |
| E00004.R44 | The inbox status command exits with 0 when the inbox is empty or idle, 10 when the user has to answer questions, 11 when `resolve` should run, and 2 when it could not run. | see business reason | prompt | resolve-44 |
| E00004.R45 | The archive command moves given files to `inbox/archive/<date>/` and moves answered questions out of `questions.md`. | see business reason | prompt | resolve-45 |
| E00004.R46 | Skills ask at most 4 questions per call with 2 to 4 options, headers of at most 12 characters and labels of one to five words, and show longer lists as numbered text. | see business reason | prompt | resolve-46 |
| E00004.R47 | A skill never calls the question tool when an answers file is given or the run is headless. | see business reason | prompt | resolve-47 |
| E00004.R48 | A refusal of the permission to run `sdd-amber` is reported as an operator error with a clear message. | see business reason | prompt | resolve-48 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| resolve-1 | At the start of every round, a pending `requests.md` is moved into a new inbox note `request-<date>-<n>.md` of source human and kind note with the text unchanged, and `requests.md` is reset to the template. |
| resolve-2 | `requests.md` is pending when its content differs from the template after normalizing whitespace, and blank otherwise. |
| resolve-3 | Taking over a blank `requests.md` changes nothing, and a missing `requests.md` is recreated from the template. |
| resolve-4 | A blank `requests.md` does not make the inbox non-empty. |
| resolve-5 | One note that contains several features is split into one feature per group of related wishes, each with its own audit event. |
| resolve-6 | Only `resolve` processes and archives inbox content; other skills only add to it. |
| resolve-7 | Reading and writing of inbox content is done by a resolver agent, so the main conversation receives only short results. |
| resolve-8 | Findings and notes are grouped by area and de-duplicated before questions are written. |
| resolve-9 | New questions are written with a placeholder number and receive their final number from the command `inbox number` right after. |
| resolve-10 | Question numbers are unique for the whole lifetime of the blueprint and are never reused, also not after archiving. |
| resolve-11 | Question numbers are allocated only from the blueprint's question counter. |
| resolve-12 | Items classified intended with evidence are bundled into one many-choice question per area, with one option per rule, all suggested; bundles of more than 26 rules are split. |
| resolve-13 | Rules that are not ticked in a bundle become individual questions in the next round. |
| resolve-14 | Individual questions are written only for unclear and suspicious items, contradictions between items, preset conflicts and human notes that leave something open. |
| resolve-15 | One round writes at most 25 questions and the summary says how many remain in the inbox. |
| resolve-16 | Clear human notes are applied in the same round without a question, with a decision record where a rule is removed or replaced. |
| resolve-17 | Where the interactive question tool is suitable the skill uses it for quick multiple-choice questions and writes the answers into `questions.md` itself; in a non-interactive run it reads the answers file. |
| resolve-18 | Answered questions are applied per area: rules and their rationale entries are written, decisions are created through the command line, fixed requirements are marked and the overview is updated. |
| resolve-19 | Rules for behavior that already exists (confirmed items from extraction) are written as implemented with the current project version as `Since` (`unreleased` while it is `0.0.0`), and all new rules otherwise as planned. |
| resolve-20 | All rules confirmed from extraction in one round are listed in one baseline event. |
| resolve-21 | After applying, the skill refreshes the indexes, validates the blueprint and archives the processed material. |
| resolve-22 | Answered questions are removed from `questions.md` and moved to the archive; inbox files whose items are all resolved are moved to `inbox/archive/<date>/`; `questions.md` itself is archived when no question is left. |
| resolve-23 | Unanswered questions and questions answered with `skip` stay in `questions.md`. |
| resolve-24 | A question answered with `drop` discards its underlying items without changing the blueprint. |
| resolve-25 | Nothing in `inbox/archive/` is read by any skill, agent or script. |
| resolve-26 | Every request is turned into atomic requirements automatically and without asking the user: split, de-duplicated, rewritten in new words, classified and mapped to rules. |
| resolve-27 | Notes that describe the same feature become one feature before its requirements are derived. |
| resolve-28 | A feature is applied only when every point of the readiness check is settled by the request, a default or an answer. |
| resolve-29 | The readiness check requires concrete expected results; named inputs and triggers; defined error and edge behavior; clear permissions and roles; clear interaction with existing rules; known effects on persisted data and contracts; a behavior test that can be written from the rule text alone; checked architecture triggers; and a recorded business reason. |
| resolve-30 | Where a defensible default exists that does not change what the user asked for, it is written into the rules and listed under Readiness in the audit event, without a question. |
| resolve-31 | A question is always written when a wish allows several readings with different behavior, contradicts an existing rule, fixed requirement or user decision, changes persisted data or a contract incompatibly, or needs a literal wording that is missing. |
| resolve-32 | All questions of one feature are written in the same round. |
| resolve-33 | A feature without open questions is applied in the same round without any confirmation. |
| resolve-34 | When the project setting `confirmFeatures` is on, one many-choice question per feature with one option per drafted rule is written before the feature is applied. |
| resolve-35 | A missing business reason is recorded as not stated and does not cause a question, unless the project setting `requireReasons` is on; then one question per feature asks for it. |
| resolve-36 | Every reason given in the source is written into the rationale of the affected specs in new words with its full substance. |
| resolve-37 | Applying a feature writes its rules as planned, creates decision records where a choice was made and creates a feature event with a fresh summary; the user's wording is not copied. |
| resolve-38 | A note that changes an earlier feature produces a feature-change event that names the earlier event. |
| resolve-39 | When an architecture trigger applies, the architecture comparison runs during resolve, before anything is built. |
| resolve-40 | Resolve builds nothing. |
| resolve-41 | The answer command validates an answer against the question's kind and options, writes the answer line atomically and refreshes the inbox status; an unknown ID or invalid answer changes nothing and exits with code 1. |
| resolve-42 | One call of the answer command can answer several questions, including many-choice questions with several keys. |
| resolve-43 | The command to add a note from outside creates an inbox note with a correct header, uses `external` as source unless another is given, and returns the note's reference. |
| resolve-44 | The inbox status command exits with 0 when the inbox is empty or idle, 10 when the user has to answer questions, 11 when `resolve` should run, and 2 when it could not run. |
| resolve-45 | The archive command moves given files to `inbox/archive/<date>/` and moves answered questions out of `questions.md`. |
| resolve-46 | Skills ask at most 4 questions per call with 2 to 4 options, headers of at most 12 characters and labels of one to five words, and show longer lists as numbered text. |
| resolve-47 | A skill never calls the question tool when an answers file is given or the run is headless. |
| resolve-48 | A refusal of the permission to run `sdd-amber` is reported as an operator error with a clear message. |

## Assumptions
None.
