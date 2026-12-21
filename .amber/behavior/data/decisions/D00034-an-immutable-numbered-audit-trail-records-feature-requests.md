# D00034 – An immutable, numbered audit trail records feature requests (as summary and requirements, never verbatim) and architecture decisions; status is computed

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-77, status-22

## Context
The user needs to know which requirements were asked for and whether they are done, and why an architecture was chosen, readable by people and other software.

## Decision
`.amber/audit/` holds one immutable numbered event file `E<nnnnn>-<kind>-<title>.md` per feature, feature change, baseline, architecture decision and rebuild. IDs are allocated only by the CLI. The status of a feature is computed from the current specs and never stored. `audit/index.json` and `index.md` are generated and deterministic.

## Consequences
Rules written by hand have no origin and are reported as warnings. A later change to a feature is a new event.

## Alternatives considered
- Store a status in each event – rejected: events are immutable, so the status would go stale.
