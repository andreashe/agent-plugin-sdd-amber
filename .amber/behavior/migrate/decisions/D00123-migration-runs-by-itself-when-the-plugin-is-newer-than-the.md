# D00123 – Migration runs by itself when the plugin is newer than the blueprint

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: migrate-6, migrate-9, migrate-10, migrate-11, migrate-12, migrate-13, hooks-19, hooks-69, api-67

## Context
After a plugin update the user had to notice the message, type `/sdd-amber:migrate` and confirm. The user wants this to happen by itself.

## Decision
The session start and the start check of every skill run the migration when the plugin is newer than the blueprint (format or rulebook). The backup is always made first. The skill `migrate` stays for a preview, a retry and the cases that need a person, and it no longer asks. This replaces the confirmation of `migrate` that D00111 had kept.

## Consequences
Files under `.amber/` may change at a session start after an update; the session line says so and names the backup. When a step is missing nothing is touched.

## Alternatives considered
- Only the skills migrate, not the session start: rejected, small direct changes without a skill would run with an outdated rulebook.
- Ask once per update: rejected by the user.
