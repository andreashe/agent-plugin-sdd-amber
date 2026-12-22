# E00039 – Automatic migration after a plugin update

- Kind: feature-change
- Date: 2026-12-22
- Source: prompt
- Areas: migrate, hooks, api
- Rules: migrate-10, migrate-11, migrate-12, migrate-13, hooks-69, api-67
- Decisions: D00123
- Comparison: —
- Relates to: E00008

## Summary
Blueprints older than the plugin are migrated at the start of a session or skill, with a backup and a visible note.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00039.R1 | A blueprint older than the installed plugin is brought up to date without the user starting anything. | — (not stated) | prompt | migrate-10, migrate-12, migrate-13 |
| E00039.R2 | The user learns what was updated and where the backup is. | — (not stated) | prompt | migrate-11, hooks-69, api-67 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| migrate-10 | When a session or a skill starts and the plugin ships a newer blueprint format or a newer rulebook than the blueprint has, the migration runs by itself, with the usual backup and without a question. |
| migrate-11 | An automatic migration is reported once with the backup path: in the session start line or in the result of the skill's start check. |
| migrate-12 | When an automatic migration is not possible, nothing is changed; with an outdated format every skill except `migrate` and `status` then stops and points to `/sdd-amber:migrate`, and the session start line mentions it. |
| migrate-13 | The skill `migrate` applies the planned changes without asking for a confirmation. |
| hooks-69 | The session line contains only the parts that apply: an automatic migration that was just done with its backup path, open inbox items with unanswered questions, planned rules, a blueprint format that could not be migrated, untrusted project commands, and a rebuild or implement run in progress or paused with its progress. |
| api-67 | The result of the `preflight` command names a migration it carried out: from and to version, whether the rulebook was replaced, and the backup path. |

## Assumptions
None.
