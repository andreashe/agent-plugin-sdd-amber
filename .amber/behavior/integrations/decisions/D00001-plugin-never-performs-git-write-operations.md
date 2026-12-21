# D00001 – Plugin never performs git write operations

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: integrations-1, integrations-F2

## Context
Committing and pushing are the user's review point: the user reviews everything and commits it. A blueprint tool that changed the repository itself would take that control away. Two developers would also have drawn the line differently (is `git clone` a write?).

## Decision
The plugin never runs `git commit`, `git push` or any other git write operation. A git write operation is every git command that changes the repository, the index, the working tree, the configuration or a remote, and every command that contacts a remote (`clone`, `fetch`, `pull`). Read-only commands (`git status`, `git diff`, `git log`, `git ls-files`) are allowed.

## Consequences
Skills, hooks and the command-line program contain no git writes. The guard denies git writes for the plugin's agents at all times and for everyone during a run. `release` creates no tags or commits. Creating `.amber/.gitignore` is not a git write.

## Alternatives considered
- Treat `clone`, `fetch` and `pull` as harmless reads – rejected: they contact a remote and change the repository (section 1.3, principle 9).
- Let the plugin commit its own changes – rejected: the user reviews and commits themselves (section 0, rule 5).
