# E00006 – Build the review area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: review
- Rules: review-1, review-2, review-3, review-4, review-5, review-6, review-7, review-8, review-9, review-10, review-11
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the review area of the plugin: the skill `/sdd-amber:review` has a fresh agent check the code and the blueprint for quality, after deterministic checks have run.

## Business reason
A reviewer that wrote nothing and sees nothing of the earlier conversation is more critical, and deterministic facts must not be re-judged by a model. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00006.R1 | The review runs the deterministic checks first (validation, tests, API contract comparison, golden cases, and the project-wide lint command if configured) and hands the results to the reviewing agent. | see business reason | prompt | review-1 |
| E00006.R2 | A check that cannot run is reported as unverified, never as passed. | see business reason | prompt | review-2 |
| E00006.R3 | The reviewing agent runs in a fresh context and may write only into the inbox. | see business reason | prompt | review-3 |
| E00006.R4 | The agent uses the configured review model or the model given as argument. | see business reason | prompt | review-4 |
| E00006.R5 | The review checks compliance with technology decisions and fixed requirements, readability, security issues, error handling and the consistency of code with the specs. | see business reason | prompt | review-5 |
| E00006.R6 | The review checks spec quality: litmus-test violations, rules without examples, rules without a stated reason, code that defeats the stated reason of a rule, behavior described in a layer and design described in behavior. | see business reason | prompt | review-6 |
| E00006.R7 | The review reports oversized blueprint files and the results of linting and static analysis. | see business reason | prompt | review-7 |
| E00006.R8 | The review reports the assumptions that `implement` runs recorded. | see business reason | prompt | review-8 |
| E00006.R9 | The review writes its report to `inbox/review-<date>.md` as finding blocks of type problem, each with a severity of high, medium or low; when a report for the same date exists, a counter is appended. | see business reason | prompt | review-9 |
| E00006.R10 | The review never changes code or specs. | see business reason | prompt | review-10 |
| E00006.R11 | By default the review covers the whole project; with an area argument it covers only that area and its mapped files, and for large projects it reviews area by area with one agent each. | see business reason | prompt | review-11 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| review-1 | The review runs the deterministic checks first (validation, tests, API contract comparison, golden cases, and the project-wide lint command if configured) and hands the results to the reviewing agent. |
| review-2 | A check that cannot run is reported as unverified, never as passed. |
| review-3 | The reviewing agent runs in a fresh context and may write only into the inbox. |
| review-4 | The agent uses the configured review model or the model given as argument. |
| review-5 | The review checks compliance with technology decisions and fixed requirements, readability, security issues, error handling and the consistency of code with the specs. |
| review-6 | The review checks spec quality: litmus-test violations, rules without examples, rules without a stated reason, code that defeats the stated reason of a rule, behavior described in a layer and design described in behavior. |
| review-7 | The review reports oversized blueprint files and the results of linting and static analysis. |
| review-8 | The review reports the assumptions that `implement` runs recorded. |
| review-9 | The review writes its report to `inbox/review-<date>.md` as finding blocks of type problem, each with a severity of high, medium or low; when a report for the same date exists, a counter is appended. |
| review-10 | The review never changes code or specs. |
| review-11 | By default the review covers the whole project; with an area argument it covers only that area and its mapped files, and for large projects it reviews area by area with one agent each. |

## Assumptions
None.
