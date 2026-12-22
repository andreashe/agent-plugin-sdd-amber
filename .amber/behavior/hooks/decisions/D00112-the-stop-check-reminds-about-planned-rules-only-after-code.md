# D00112 – The stop check reminds about planned rules only after code was edited

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: hooks-66, hooks-38

## Context

After `resolve` wrote new planned rules, the stop check told the user "These rules are still planned ... run promote". Planned rules are the normal result of `resolve`; the reminder is only useful after code was edited.

## Decision

The stop check lists planned rules only for areas whose source files were edited in the session. An edited spec alone no longer triggers the planned-rule reminder. Rules without an audit event are still listed for edited specs.

## Consequences

No false reminder after `resolve`. A forgotten promote after code changes is still caught.

## Alternatives considered

Silence the reminder completely (rejected: it catches forgotten promotes).
