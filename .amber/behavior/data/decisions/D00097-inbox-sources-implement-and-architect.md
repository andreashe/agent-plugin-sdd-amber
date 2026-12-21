# D00097 – Inbox sources implement and architect

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-48, data-93

## Context
Section 3.8 lists the inbox sources without `implement` and `architect`. Implement runs (assumptions, test doubts) and the architect agent write inbox notes; with the old list their notes would only validate as `external` with a `From:` line.

## Decision
The allowed `source` values become human, extract, review, rebuild, presets, migrate, resolve, hook, implement, architect and external. Rule data-48 is replaced by data-93. `inbox add --source implement|architect` writes the real source; code paths that wrote `external` for these notes use the new values.

## Consequences
The inbox-status schema enum and the parser constant change. The judge still has no inbox access and reports open points in its result.

## Alternatives considered
- Keep `external` with a `From:` line - rejected: loses the machine-readable origin of the note.
