# D00088 – The Stop hook clears the edit log while a run is running

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-32, hooks-39

## Context
Section 6.3 skips the blueprint check while a run is running but does not say what happens to the edit log. The run's own agents edit many files in the session.

## Decision
While a run is running (step 2 of the Stop hook) the edit log of the session is cleared at every evaluation. The blueprint check later starts from the edits made after the run.

## Consequences
No reminder about the run's own edits when the run ends. Edits the user makes by hand during a run are not reminded about either.

## Alternatives considered
- Keep the log untouched during a run – rejected: the first stop after the run would list every area the run built and name rules that the run has just promoted.
