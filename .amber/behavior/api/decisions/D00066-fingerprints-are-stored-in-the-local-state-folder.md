# D00066 – Fingerprints are stored in the local state folder

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: api-31

## Context
The rebuild stores hashes of the test files when an area turns red and verifies them in every later gate. The store must be written only by the command line.

## Decision
`fingerprint --store` writes `.amber/.state/fingerprints.json` (hashes per area, the protected files and a hash of the test-related keys of `amber.json`). Line endings are normalised before hashing, so a checkout with other line endings still matches. Verification reports changed and deleted files, and files that match `.lock-tests` but are not in the store as added.

## Consequences
The guard already denies writes to `.amber/.state/**`, so no new protected path is needed. The store is local: a rebuild resumed from another clone has no fingerprints and the verification is unverified until the red gates are repeated.

## Alternatives considered
- A committed file `.amber/fingerprints.json`: rejected for now, the guard policy A does not list it.
- Store the hashes in `rebuild-state.json`: rejected, `fingerprint` also serves manual locking.
