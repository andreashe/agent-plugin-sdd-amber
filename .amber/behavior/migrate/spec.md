# Migrate

<!-- amber:area id=migrate -->

## Purpose
The skill `/sdd-amber:migrate` brings a blueprint written in an older format up to the format the plugin supports, and replaces the managed part of the rulebook when the plugin ships a newer one. It serves the user after a plugin update.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| migrate-1 | Before changing anything the command copies `.amber/` (without `.state/` and `inbox/archive/`) to `.amber/.state/backup-<timestamp>/` and prints that path. | implemented | unreleased | test | — |
| migrate-2 | A dry run prints the planned changes and writes nothing. | implemented | unreleased | test | — |
| migrate-3 | Migration steps are applied in order, one per format version, and the changes are reported. | implemented | unreleased | test | — |
| migrate-4 | Anything ambiguous is written to `inbox/migrate-<date>.md` instead of being guessed. | implemented | unreleased | test | — |
| migrate-5 | When the blueprint's format version is higher than the plugin supports, the command stops and says the plugin must be updated, and every skill stops likewise. | implemented | unreleased | test | — |
| migrate-6 | ~~When the blueprint's format version is lower, every skill except `migrate` and `status` stops and points to `/sdd-amber:migrate`.~~ | removed | — | test | D00123 |
| migrate-7 | The managed block of `.amber/README.md` is replaced when the plugin ships a newer rulebook, even if the format version is unchanged, and the rest of the file stays untouched. | implemented | unreleased | test | — |
| migrate-8 | The first release contains the migration framework with no steps, proven by a test with a synthetic version-0 fixture. | implemented | unreleased | test | — |
| migrate-9 | ~~The session start line mentions an outdated format.~~ | removed | — | test | D00123 |
| migrate-10 | When a session or a skill starts and the plugin ships a newer blueprint format or a newer rulebook than the blueprint has, the migration runs by itself, with the usual backup and without a question. | implemented | unreleased | test | D00123 |
| migrate-11 | An automatic migration is reported once with the backup path: in the session start line or in the result of the skill's start check. | implemented | unreleased | test | D00123 |
| migrate-12 | When an automatic migration is not possible, nothing is changed; with an outdated format every skill except `migrate` and `status` then stops and points to `/sdd-amber:migrate`, and the session start line mentions it. | implemented | unreleased | test | D00123 |
| migrate-13 | The skill `migrate` applies the planned changes without asking for a confirmation. | implemented | unreleased | test | D00123 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| migrate-F1 | The skill is named `migrate`, is started as `/sdd-amber:migrate`, can be started only by the user, and takes no argument. | planned | — | test | build-instructions-v2.md section 5.0 and 5.8 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| migrate-1, migrate-2, migrate-3, migrate-4 | Changing a whole blueprint risks data loss, so every step must be reversible and previewable. | stated | D00008 |
| migrate-5, migrate-6, migrate-7, migrate-8, migrate-9 | A blueprint written by a newer plugin must never be damaged by an older one. | stated | D00002 |
| migrate-F1 | Skill name and access are user mandates. | stated | D00008 |
| migrate-10, migrate-11, migrate-12, migrate-13 | After a plugin update the user should not have to know or do anything; the backup keeps the change reversible. | stated | D00123 |

## Out of scope
Migrating project source code or documentation, and downgrading a blueprint.

## Open points
None.
