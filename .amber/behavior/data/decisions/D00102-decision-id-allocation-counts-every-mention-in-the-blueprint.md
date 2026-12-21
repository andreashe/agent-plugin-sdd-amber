# D00102 – Decision ID allocation counts every mention in the blueprint

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: data-39

## Context
Spec 3.4 says `decision new` scans the whole blueprint for the highest ID. B15 noticed that the scan also counts decision IDs written in free text (specs, events, overview), not only record files and index rows.

## Decision
Keep the broad scan. A mention of `D<nnnnn>` anywhere in the Markdown of the blueprint (the `archive` and `.state` folders excluded) counts. IDs are never reused, so an ID that is cited but whose record is missing (removed by hand, merged from another branch) must stay burned. The own blueprint is consistent: the highest mention equals the highest record file.

## Consequences
A typo such as a wrong ID in a spec would move the counter to a far higher number. `validate` does not flag this; the fix is to correct the typo. Test `[data-39]` covers the event-mention case.

## Alternatives considered
- Count only record files and index rows - rejected: allows reuse of an ID that is cited in specs or events when its record was lost.
