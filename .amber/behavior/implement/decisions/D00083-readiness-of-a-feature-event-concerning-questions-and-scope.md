# D00083 – Readiness of a feature event, concerning questions and scope selection

- Status: superseded by D00106
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: implement-1, implement-2, implement-3, implement-6

## Context
The spec leaves open when a readiness check "passed", when a question "concerns" a rule, and how the arguments combine.

## Decision
A feature event is ready when its Source is `prompt` (path A) or its Readiness section is recorded and shows no failed point (`not ready`, `not passed`, `failed`, an unticked `[ ]`). The latest feature or feature-change event that lists a rule decides for that rule. An unanswered (or invalidly answered) question concerns the scope when it names a rule ID in scope, or the ID of an event of the scope while the question's area is an area of the scope. `--area`, `--feature` and rule IDs combine as an intersection. Without a rule list and without `--feature`, rules that are not ready, belong to no event, belong to a layer or are verified by review are left out and reported (`summary.skipped`); an explicit selection that contains a not-ready rule stops the start. All failed preconditions are reported together and nothing is written before they all pass.

## Consequences
A project that writes Readiness texts in another style can still pass; a check that is worded with the failure markers is refused. Rules of layers and `Verify: review` rules are never built by implement and stay planned.

## Alternatives considered
- A fixed readiness grammar: rejected, the format of the Readiness text is not fixed by the spec.
- Area match alone for questions: rejected, it would block runs on unrelated questions.

