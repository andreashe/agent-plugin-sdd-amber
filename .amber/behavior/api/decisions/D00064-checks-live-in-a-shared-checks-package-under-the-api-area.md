# D00064 – Checks live in a shared checks package under the api area

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: api-31, api-32, api-36

## Context
fingerprint, progress, api-diff, golden and lock-tests are used by rebuild, review and implement, so no single skill area owns them. The commands are rules of the api area (api-31, api-32, api-36).

## Decision
The five checks live in `scripts/sdd_amber/checks/` (library functions `fingerprint.store/verify`, `progress.generate/tick/verify`, `apidiff.run`, `golden.run`, `locktests.lock_on/lock_off`), and `scripts/sdd_amber/checks/**` is listed in `areaPaths` of the area `api`. Every check returns a `CheckResult` (pass, fail, unverified) that the command prints as `sdd-amber/check-result` with exit codes 0, 1 and 3.

## Consequences
The rebuild gates (B08) and the implement run call the library, not the command line. The Stop hook and `status` map changes in this folder to the api area.

## Alternatives considered
- Put each check into the area that first uses it (rebuild): rejected, review and implement use them too.
- One package per check: rejected, they share the result type.
