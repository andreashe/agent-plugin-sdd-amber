# D00126 – A rebuild ends with the review loop and a release like implement

- Status: accepted
- Date: 2026-12-23
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: rebuild-56, rebuild-57, rebuild-58, rebuild-59, rebuild-60, rebuild-61, rebuild-62

## Context
`implement` ends with an independent review whose findings are fixed automatically, and with a release. A rebuild only wrote a review report into the inbox and stopped there. The user expects both kinds of run to end alike and does not want an issue to be tried twice, because a second attempt rarely gets better. Also, technology rules written by the architect during a rebuild were checked by nobody and stayed planned.

## Decision
The rebuild uses the review loop of `implement` (D00116) after the verification and before the documentation: review, fix, next review, with the same limit `implement.reviewRounds` and the same memory of findings already sent. Because a fix changes verified code, its gate repeats the lint check and all hard checks of the verification with the recorded verdicts. Planned rules verified by review that the rebuild's checklist does not contain are given to the reviewer and become implemented when no open finding names them. Unresolved findings become one decision with status `shortcut`. When the run is done, the skill starts `release` (as D00114 does for `implement`).

## Consequences
A rebuild takes longer by at most the configured rounds. The inbox no longer receives a review report from a rebuild. `review-at-end: no` still switches the loop off.

## Alternatives considered
- Keeping the report in the inbox: rejected, the user has to act on findings a model can fix.
- Repeating until nothing is found: rejected, it may never end.
- Running the verifier agent again after each fix: rejected, the hard checks run again anyway and the next review looks at the change.
