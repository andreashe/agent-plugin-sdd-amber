# D00007 – Rules have permanent IDs; behavior changes create new rules

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-13, data-15, data-16, data-22

## Context
Tests, the audit trail and the changelog refer to rules by ID. Editing a rule in place when its behavior changes would silently change what the tests and history mean.

## Decision
Rules have permanent IDs `<area>-<n>` that are never reused or renumbered. A change that does not alter behavior edits the text in place. A change that alters behavior marks the old rule `removed` (struck through, with its removing decision), adds a new rule with a new ID, and links both through a decision record.

## Consequences
Removed rules stay in the table, so the highest number is always visible. Area and layer IDs cannot be renamed, because rule IDs derive from them.

## Alternatives considered
- Edit rules in place for every change – rejected: tests, IDs and the changelog would lose their meaning (section 3.3).
- Renumber after removals – rejected: tests and audit events refer to the old IDs.
