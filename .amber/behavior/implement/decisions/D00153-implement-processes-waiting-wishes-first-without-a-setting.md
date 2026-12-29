# D00153 – Implement processes waiting wishes first, without a setting for it

- Status: accepted
- Date: 2026-12-29
- Version: 0.3.0
- Origin: user
- Supersedes: —
- Rules: implement-36, implement-37, implement-38, implement-39, api-82

## Context
Whoever types `implement` wants waiting wishes built, but had to start `resolve` first. The user described the behavior and asked for no setting: running `resolve` alone first already gives control. The change touches the code of several areas (trigger T3); no comparison was made, because the solution was given.

## Decision
Without arguments and without an unfinished run, the skill starts `resolve` once when something new waits, then builds. The command line decides what counts as waiting and reports it in the start check. A given scope or an unfinished run leaves the inbox alone. `implement` itself can still be started only by the user.

## Consequences
One command leads from the wish to the software. A misunderstood wish may be built before anybody reads its rules; the final summary therefore names the choices made.

## Alternatives considered
- A setting to switch it off: rejected by the user, running `resolve` first has the same effect.
- An option of `resolve` that builds afterwards: rejected, the model would have to be allowed to start a build.
- Process everything in the inbox, also review findings: rejected, a build would then contain fixes nobody asked for.
