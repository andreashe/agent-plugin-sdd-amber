# D00005 – The litmus test decides what belongs in a spec

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-11

## Context
The blueprint describes the what and why. Implementation details would be copied into every rebuild and would turn accidents into requirements.

## Decision
A sentence belongs in a `spec.md` only if it would still be true after rewriting the code from scratch, even in another programming language. If not, it is implementation and does not belong there.

## Consequences
Specs say 'A child pays 30 EUR per year', never which function computes it. Reviews and the resolver check specs against this test; layers hold technology choices.

## Alternatives considered
- Allow implementation notes in specs – rejected: a rebuild would inherit them as requirements.
