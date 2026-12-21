# D00024 – Presets never overwrite a filled layer

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: presets-7, presets-8, presets-10

## Context
Installing a preset must never destroy what a project has already written down.

## Decision
A preset is installed only into an empty layer (its `spec.md` identical to the template). A layer that already has content is never overwritten or merged; the differences are written to `inbox/preset-<name>-conflict.md` for `resolve`. The same applies to a different version of an installed preset.

## Consequences
Installation is idempotent. Existing project files are never overwritten by a preset; conflicting files are reported and skipped.

## Alternatives considered
- Merge the preset into the layer – rejected: revision 1 said both 'merge' and 'never overwrite' (section 13.2).
