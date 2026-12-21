# D00035 – Requests become atomic requirements automatically; features without open questions are applied without confirmation

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: resolve-26, resolve-33, resolve-F3

## Context
Human input is often long, repetitive and mixes several wishes. Asking the user to confirm every derived list adds workload without adding meaning.

## Decision
Every request is split, de-duplicated, rewritten clearly in new words, classified and mapped to rules automatically. If no question trigger applies, `resolve` applies the feature in the same round without confirmation. A project can opt in to confirmations with `resolve.confirmFeatures`.

## Consequences
The user reads the requirements in the audit event at any time and changes them with a new note, which becomes a `feature-change` event.

## Alternatives considered
- Confirm every feature – rejected as default: least human interaction is a goal (kept as an option).
- Use the request text directly as rules – rejected: duplicates, implicit meaning and implementation details.
