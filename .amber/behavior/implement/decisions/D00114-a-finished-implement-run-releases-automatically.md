# D00114 – A finished implement run releases automatically

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: implement-23, release-17

## Context

After `implement` the user had to type `/sdd-amber:release` to stamp the newly implemented rules with a version and write the changelog. The user wants this to follow automatically.

## Decision

When an implement run ends `done` with no blocked area, the implement skill starts the `release` skill itself, without arguments. `release` therefore may be invoked by the model (`disable-model-invocation: false`) and still asks nothing. When nothing is unreleased or the changelog is blocked, `release` stops with a message and the implement summary says so. Version numbers in project files stay untouched (needs `--bump-files`). The release never tags or commits.

## Consequences

Every finished run leaves a stamped version and a `CHANGELOG.md` section. A user who does not want that blocks the Skill permission or edits the changelog afterwards.

## Alternatives considered

Keep release manual (rejected by the user). Release inside the CLI (rejected: the changelog text needs a model).
