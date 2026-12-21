# D00082 – The JSON form of rebuild.md uses plain layer IDs

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: rebuild-config-12, rebuild-config-13

## Context
`rebuild.md` writes layers as `layers/<id>: keep|free`; the JSON schema of B03 only says that `layers` maps names to keep or free.

## Decision
The JSON form uses plain layer IDs as keys (`"tech": "free"`); `layers/<id>` keys are accepted on input and normalised. Unknown keys at the top level, in `models` and in `options` are refused like unknown keys in `rebuild.md`. `rebuild config --check` runs only the preconditions and prints the proposals for the skill (layers, build order without 'Not applicable' areas, shortcuts) as `sdd-amber/rebuild-preconditions`.

## Consequences
Integrations write the same keys they read from `rebuild config --json`.

## Alternatives considered
- Keeping the `layers/` prefix in JSON: rejected, it duplicates the folder structure in every key.
