# D00116 – An independent review loop ends every implement run

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: implement-24, implement-25, hooks-67

## Context

The user wants an independent review after every implementation, used by the AI to improve the result, without files in the inbox (which look like work for the user) and without an endless loop. The user also asked where unresolved findings belong, for example the audit.

## Decision

After `5 docs` the implement run adds `6 review <n>`: a fresh `amber-reviewer` writes its findings as JSON to `.amber/.state/review/<run>/round-<n>.json` (local state, not the inbox). The CLI fingerprints every finding (rule, file, first words of the problem). Findings of severity high or medium that were never sent before go to `7 fix <n>` (the implementer), followed by the next review, while rounds are left (`implement.reviewRounds`, default 2, 0 switches it off). A finding is sent to a fix at most once; one that comes back, and new findings of the last round, stay unresolved. Low findings are only recorded. A review that cannot produce a valid file ends the loop without blocking the run; a fix that breaks tests blocks the run like the docs step. When the run ends, unresolved findings become one decision record with status `shortcut` (known debt, `Origin: ai`). The audit is not used: it records what was asked for and why, while open findings are decided debt, which the decision index already models with the status `shortcut`. `progress.json` and `status.json` show the round, the maximum, open, fixed and unresolved findings.

## Consequences

Every run ends with an independent check and at most `reviewRounds` fix rounds; the number of agent starts is bounded. Unresolved findings are visible in the decision index and in `status`. The guard lets only `amber-reviewer` write `.amber/.state/review/**`.

## Alternatives considered

Write review findings to the inbox (rejected: the user thinks an answer is needed). A new audit kind for reviews (rejected: changes the audit format; the audit is the record of requests). Repeat until no findings remain (rejected: risk of an endless loop).
