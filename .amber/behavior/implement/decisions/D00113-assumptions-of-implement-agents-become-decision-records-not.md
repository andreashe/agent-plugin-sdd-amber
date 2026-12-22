# D00113 – Assumptions of implement agents become decision records, not inbox notes

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: implement-22, implement-12

## Context

After a finished implement run the inbox held `implement-assumption-<date>.md` with many points the rules had left open (location of the main package, line terminator, ...). The next `resolve` would turn them into questions, although the implementing agents had already chosen a sensible reading.

## Decision

When a run ends, the CLI turns every assumption note of the run into a decision record with `Origin: ai` (titled as best-practice assumptions of the area, linked to the rules it names) and moves the note to the inbox archive. The inbox is not asked about them. Agents still write the note during the run; the resolver is told to settle such points in the rules in advance.

## Consequences

No follow-up questions after `implement`. Every assumption stays traceable in the decision index. A wrong reading is corrected by a new wish.

## Alternatives considered

Leave the notes in the inbox (rejected: causes questions). Delete the notes (rejected: assumptions would get lost).
