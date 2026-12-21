# D00046 – Marketplace file for the same repository

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: integrations-8, operations-1, operations-2

## Context
Verified in B01 (V5): a marketplace needs `name`, `owner.name` and `plugins[]`; an entry needs `name` and `source` (`"./"` for the repository root), and its name must equal the manifest name. A missing marketplace `description` is a warning that fails `--strict`.

## Decision
`.claude-plugin/marketplace.json` has the name `sdd-amber-marketplace`, a description, an owner, and one plugin entry `sdd-amber` with source `./`. `claude plugin validate . --strict` must pass. `--plugin-dir` stays the quickest local method; installation documentation also shows `claude plugin marketplace add` and `claude plugin install sdd-amber@sdd-amber-marketplace`.

## Consequences
Users can install from the repository without a separate marketplace repository.

## Alternatives considered
- Document `--plugin-dir` as the only local installation method – the fallback of section 0.2 (V5) – rejected because a same-repository marketplace is supported.
