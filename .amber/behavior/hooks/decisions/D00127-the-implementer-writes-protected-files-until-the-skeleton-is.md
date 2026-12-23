# D00127 – The implementer writes protected files until the skeleton is done

- Status: accepted
- Date: 2026-12-23
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: hooks-55, hooks-70

## Context

The skeleton step of a rebuild tells the implementer to create the test runner. The architect lists that file as a protected path one step earlier. The guard denied protected paths to the implementer at all times, although they are meant to be protected only from the end of the skeleton step on. A rebuild with a test runner of its own could not get past the skeleton: every attempt met the same denial.

## Decision

hooks-70 replaces hooks-55. While a rebuild is running and its skeleton step is not finished, the implementer may write the protected paths. Test paths, locked files and the rest of `.amber/` stay denied. When the skeleton gate has passed, the protected paths are denied for everyone, as before.

## Consequences

The gate stores the hashes of the protected files when the skeleton passes, so later changes are still detected. Outside a rebuild, and while a rebuild is paused, the implementer still may not write protected paths. A protected path that also lies under the test paths stays denied during the skeleton step.

## Alternatives considered

- Fill the protected paths only after the skeleton: rejected, the architect decides them and the settings must be complete at the architecture gate.
- Let the command line write the runner: rejected, its content depends on the chosen technology.
- Open the protected paths to every agent during the skeleton: rejected, only the implementer works in that step.
