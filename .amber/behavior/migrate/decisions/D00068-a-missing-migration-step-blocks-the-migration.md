# D00068 – A missing migration step blocks the migration

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: migrate-3, migrate-8

## Context
The migration framework ships without steps (format 1 is the first version). A blueprint with an older format that has no step for a version cannot be migrated safely.

## Decision
`migrate` stops with the result `blocked`, changes nothing, writes a note to `inbox/migrate-<date>.md` and exits with 1 when a version between the blueprint's format and the supported one has no registered step. Steps are registered with `register_step(version, function)`; they change files only through the step context so that `--dry-run` can list the changes.

## Consequences
A version-0 blueprint cannot be migrated by a plugin that ships no step for version 1; the test registers a step of its own. The managed block of the rulebook is replaced only when the migration can run.

## Alternatives considered
- Bump the version without a step: rejected, it would hide a missing migration.
