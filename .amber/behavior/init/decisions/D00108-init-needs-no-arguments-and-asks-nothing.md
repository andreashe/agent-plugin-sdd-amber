# D00108 – Init needs no arguments and asks nothing

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: init-24, init-25

## Context

`/sdd-amber:init` asked for a project description, proposed areas, asked about the test setup and about trust. The user wants to start without arguments and without knowing anything about the project yet.

## Decision

`init` takes no arguments and asks nothing. It creates the standard files, the reference blocks and stores the test setup when the project files show one, with trust. Areas come into being through `resolve` (`area add`) when wishes need them. An argument text is optional and only fills the description.

## Consequences

Fewer steps, faster start. Rules init-7, init-8, init-9, init-13 and init-15 are removed; init-20 now adds missing files without offering.

## Alternatives considered

Keep a short dialog (rejected by the user).
