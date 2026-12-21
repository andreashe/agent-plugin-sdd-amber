# D00076 – Rebuild fingerprints are mirrored into rebuild-state.json

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: rebuild-24, rebuild-25, rebuild-5

## Context
The hash store of the fingerprint check is local state (`.amber/.state/fingerprints.json`, ignored by git, D00066), but a rebuild must be continuable from another clone (section 3.12). A resumed run in a fresh clone would have no hashes of the earlier areas and could not detect weakened tests.

## Decision
After every store (red gate, skeleton gate) the rebuild copies the store into the committed `rebuild-state.json` under `fingerprints`. Before every verification it writes mirrored entries that the local store lacks back into the local store. The store itself stays where it is.

## Consequences
A changed test file is detected in any clone that has the state file. The guard needs no change: `rebuild-state.json` is already a script-owned file (policy A). The state file grows by one hash per test file.

## Alternatives considered
- Moving the hash store into `.amber/` (committed): rejected, it would change the fingerprint command of B06 and policy A for every project, not only rebuilds.
- Recomputing hashes at resume: rejected, it would accept tests weakened between the interruption and the resume.
