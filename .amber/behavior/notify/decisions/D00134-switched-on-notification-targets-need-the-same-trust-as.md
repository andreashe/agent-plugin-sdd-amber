# D00134 – Switched-on notification targets need the same trust as project commands

- Status: superseded by D00138
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: api-18, api-71, notify-4

## Context
The settings file is part of the repository. A foreign or changed repository could name a target and send project content, or values of environment variables, away from the user's machine.

## Decision
Switched-on targets are part of the content that the trust command shows and confirms. Without switched-on targets the confirmation stays exactly as before.

## Consequences
Existing projects keep their trust. Switching a target on, or changing one, requires `sdd-amber trust` again, which also covers the project commands.

## Alternatives considered
- No confirmation because the switch is in the settings - rejected: the settings come with the repository.
- A second, separate confirmation - rejected: one more step for the user with no gain.
