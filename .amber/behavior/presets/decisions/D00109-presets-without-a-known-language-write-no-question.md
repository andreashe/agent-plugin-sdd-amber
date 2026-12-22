# D00109 – Presets without a known language write no question

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: presets-26, presets-23

## Context

The `linting` preset wrote an inbox question when no language was detected, and that question reached the user before any code existed.

## Decision

No question is written. The tools stay `None chosen yet.` until a language is known from project files or from `layers/tech`; installing the preset again then completes the tools by itself and records a decision.

## Consequences

Fewer questions. The completion needs one more `presets install` call (the `implement` and `resolve` skills do not run it automatically).

## Alternatives considered

Choose a default language (rejected: wrong guesses); keep the question (rejected by the user).
