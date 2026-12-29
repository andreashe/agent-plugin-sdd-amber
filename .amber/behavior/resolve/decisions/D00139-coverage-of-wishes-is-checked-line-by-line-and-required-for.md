# D00139 – Coverage of wishes is checked line by line and required for a release

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: resolve-62, resolve-63, resolve-64, resolve-65, resolve-66, resolve-67, implement-30, implement-31, implement-32, implement-33, implement-34, implement-35, release-18, release-19, data-97, data-98, api-78, api-79, api-80, api-81, status-36, api-F13

## Context
A wish could lose a sentence on its way to the requirements, a review was an unproven statement, and a release could contain features with unbuilt parts. All of this was visible in the audit status, but nothing stopped it. The user accepts existing tests and an independent reviewer as proof and wants the check to run by itself, limited to new features.

## Decision
Coverage is checked at three points. While a wish is resolved, a script checks that every line leads to a requirement or a stated reason, and a fresh reviewer compares the meaning. While a feature is built, the existing reviewer names file and lines for each rule of the run. A release stops while a requirement of a feature in it is not proven. Scripts decide wherever they can; a verdict "unsure" does not count as proof.

The strength of tests is checked only when the project switches it on. It works on a temporary copy, so that an interruption never leaves changed code behind, and calls a rule weak only when none of the tried changes is noticed, which avoids false alarms. The user chose the design, so there was no architecture comparison.

## Consequences
Each wish costs one more agent start, and a second one when something was missed. Building only part of a feature stops the automatic release until the rest is built or the user accepts the gap. Rules verified by review need a named place; the call without one no longer promotes.

A second model can share a misunderstanding of the first one, so the check lowers the risk of a misread wish and does not remove it.

## Alternatives considered
- Check all rules of the project in each run - rejected by the user: long runs.
- Strength check always on - rejected by the user: existing tests are trusted, and each check costs test runs.
- Change the code in the project itself for the strength check - rejected: an interruption would leave broken code.
- Only report gaps - rejected: they were already visible and stayed open.
