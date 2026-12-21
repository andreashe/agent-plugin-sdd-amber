# D00073 – Supersede links come from the winning variant, Origin user from a stated preference

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: architect-30, architect-31

## Context
architect-31 sets supersede links 'when the winner supersedes an existing technology decision', and architect-30 gives Origin user only when the winner matches the user's stated preference. Both need data the CLI can read.

## Decision
A variant lists the `layers/tech` decisions it replaces in an optional `supersedes` field (validated: existing, not yet superseded, in `layers/tech`). `arch record` sets the supersede links for the winner's list only. `arch new --supersedes` records the candidates of trigger T1 in the state and the brief. `arch new --started-by user --preference <text>` records a stated preference; the decision gets Origin user when the preference occurs (case-insensitive) in the winner's title, summary or an external dependency name.

## Consequences
A variant that keeps the old decision does not supersede it. The variant schema gains the optional `supersedes` field.

## Alternatives considered
- Always superseding the decisions named at `arch new`: rejected, a 'keep' variant can win.
- Letting the model decide the origin: rejected, the origin must be computed, not judged.
