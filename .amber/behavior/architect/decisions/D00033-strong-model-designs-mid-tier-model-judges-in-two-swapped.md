# D00033 – Strong model designs, mid-tier model judges in two swapped passes, strong model only on disagreement

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: architect-19, architect-26, architect-F3

## Context
The design step decides the quality of the options; judging with a rubric and CLI metrics is a structured task. A model tends to prefer its own text.

## Decision
A strong model (`architect`, default `opus`) designs the variants once. A mid-tier model (`judge`, default `sonnet`) scores them in two passes with the variant order swapped. Only if the passes disagree on the winner does the strong model run a third pass. Ties are broken deterministically by the CLI.

## Consequences
Expensive reasoning is used only where it pays off. A judge other than the designer reduces self-preference.

## Alternatives considered
- Strong model for all passes – rejected: unnecessary token cost.
- One judging pass – rejected: order effects would go undetected.
