# Review

<!-- amber:area id=review -->

## Purpose
The skill `/sdd-amber:review` has a fresh agent check the code and the blueprint for quality, after deterministic checks have run. It serves the user after a feature is finished or before a release, and ends with a report in the inbox.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| review-1 | The review runs the deterministic checks first (validation, tests, API contract comparison, golden cases, and the project-wide lint command if configured) and hands the results to the reviewing agent. | implemented | unreleased | review | — |
| review-2 | A check that cannot run is reported as unverified, never as passed. | implemented | unreleased | review | — |
| review-3 | The reviewing agent runs in a fresh context and may write only into the inbox. | implemented | unreleased | test | — |
| review-4 | The agent uses the configured review model or the model given as argument. | implemented | unreleased | review | — |
| review-5 | The review checks compliance with technology decisions and fixed requirements, readability, security issues, error handling and the consistency of code with the specs. | implemented | 0.1.0 | test | — |
| review-6 | The review checks spec quality: litmus-test violations, rules without examples, rules without a stated reason, code that defeats the stated reason of a rule, behavior described in a layer and design described in behavior. | implemented | unreleased | review | — |
| review-7 | The review reports oversized blueprint files and the results of linting and static analysis. | implemented | unreleased | review | — |
| review-8 | The review reports the assumptions that `implement` runs recorded. | implemented | unreleased | review | — |
| review-9 | The review writes its report to `inbox/review-<date>.md` as finding blocks of type problem, each with a severity of high, medium or low; when a report for the same date exists, a counter is appended. | implemented | unreleased | review | — |
| review-10 | The review never changes code or specs. | implemented | unreleased | review | — |
| review-11 | By default the review covers the whole project; with an area argument it covers only that area and its mapped files, and for large projects it reviews area by area with one agent each. | implemented | unreleased | review | — |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| review-F1 | The skill is named `review`, is started as `/sdd-amber:review`, may also be started by the model, and accepts the optional arguments `[--area <name>] [--model <alias>]`. | implemented | unreleased | test | build-instructions-v2.md section 5.0 and 5.6 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| review-1, review-2, review-3, review-4 | A reviewer that wrote nothing and sees nothing of the earlier conversation is more critical, and deterministic facts must not be re-judged by a model. | derived | D00022 |
| review-5, review-6, review-7, review-8 | The review exists to find drift between code and blueprint and weak specs. | stated | D00038 |
| review-9, review-10, review-11 | The user decides what happens with findings; the review must not change anything on its own. | stated | D00010 |
| review-F1 | Skill name and arguments are user mandates. | stated | D00022 |

## Out of scope
Fixing findings (that is the user's decision followed by `resolve` or `implement`) and running after every small change.

## Open points
None.
