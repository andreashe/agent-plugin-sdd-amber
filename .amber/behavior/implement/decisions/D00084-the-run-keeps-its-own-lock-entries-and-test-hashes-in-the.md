# D00084 – The run keeps its own lock entries and test hashes in the implement state

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: implement-8, implement-9, implement-11, implement-14

## Context
A rebuild and the user also use `.amber/.lock-tests` and the shared fingerprint store; an implement run must remove exactly its own entries on done and abort.

## Decision
The run records the lines it added (`lock.added`), whether the file existed before, and whether it was empty (an empty file already locks everything under `testPaths`, so nothing is added then). Done and abort remove only the recorded lines and delete a file the run created when nothing is left. The hashes of the locked test files live in the run state (`locked`: area to file to hash); the green and docs gates compare them, so the shared fingerprint store is not touched.

## Consequences
Locked test files are checked from the run's own record; a file locked by someone else is not hashed by the run.

## Alternatives considered
- Using `fingerprint --store` per area: rejected, stale hashes of earlier runs in the shared store would fail unrelated gates.

