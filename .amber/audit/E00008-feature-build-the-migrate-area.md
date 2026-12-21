# E00008 – Build the migrate area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: migrate
- Rules: migrate-1, migrate-2, migrate-3, migrate-4, migrate-5, migrate-6, migrate-7, migrate-8, migrate-9
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the migrate area of the plugin: the skill `/sdd-amber:migrate` brings a blueprint written in an older format up to the format the plugin supports, and replaces the managed part of the rulebook when the plugin ships a newer one.

## Business reason
Changing a whole blueprint risks data loss, so every step must be reversible and previewable. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00008.R1 | Before changing anything the command copies `.amber/` (without `.state/` and `inbox/archive/`) to `.amber/.state/backup-<timestamp>/` and prints that path. | see business reason | prompt | migrate-1 |
| E00008.R2 | A dry run prints the planned changes and writes nothing. | see business reason | prompt | migrate-2 |
| E00008.R3 | Migration steps are applied in order, one per format version, and the changes are reported. | see business reason | prompt | migrate-3 |
| E00008.R4 | Anything ambiguous is written to `inbox/migrate-<date>.md` instead of being guessed. | see business reason | prompt | migrate-4 |
| E00008.R5 | When the blueprint's format version is higher than the plugin supports, the command stops and says the plugin must be updated, and every skill stops likewise. | see business reason | prompt | migrate-5 |
| E00008.R6 | When the blueprint's format version is lower, every skill except `migrate` and `status` stops and points to `/sdd-amber:migrate`. | see business reason | prompt | migrate-6 |
| E00008.R7 | The managed block of `.amber/README.md` is replaced when the plugin ships a newer rulebook, even if the format version is unchanged, and the rest of the file stays untouched. | see business reason | prompt | migrate-7 |
| E00008.R8 | The first release contains the migration framework with no steps, proven by a test with a synthetic version-0 fixture. | see business reason | prompt | migrate-8 |
| E00008.R9 | The session start line mentions an outdated format. | see business reason | prompt | migrate-9 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| migrate-1 | Before changing anything the command copies `.amber/` (without `.state/` and `inbox/archive/`) to `.amber/.state/backup-<timestamp>/` and prints that path. |
| migrate-2 | A dry run prints the planned changes and writes nothing. |
| migrate-3 | Migration steps are applied in order, one per format version, and the changes are reported. |
| migrate-4 | Anything ambiguous is written to `inbox/migrate-<date>.md` instead of being guessed. |
| migrate-5 | When the blueprint's format version is higher than the plugin supports, the command stops and says the plugin must be updated, and every skill stops likewise. |
| migrate-6 | When the blueprint's format version is lower, every skill except `migrate` and `status` stops and points to `/sdd-amber:migrate`. |
| migrate-7 | The managed block of `.amber/README.md` is replaced when the plugin ships a newer rulebook, even if the format version is unchanged, and the rest of the file stays untouched. |
| migrate-8 | The first release contains the migration framework with no steps, proven by a test with a synthetic version-0 fixture. |
| migrate-9 | The session start line mentions an outdated format. |

## Assumptions
None.
