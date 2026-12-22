# D00111 – No skill asks in the conversation: the inbox is the dialog

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: resolve-50, resolve-17, extract-7, extract-20, extract-24, release-8, release-10, release-14

## Context

In a real run `resolve` asked quick questions in the conversation, although the question had already been written to `questions.md` and answered there. The user wants the inbox to be the only dialog: no questions during the run of resolve, implement, init, extract, release or review.

## Decision

`resolve` never asks in the conversation: new questions go to `questions.md`, answers come from there (or from an optional answers file). `extract` reads the session history only when the user typed `--history`, creates missing areas by itself and starts without a cost confirmation. `release` takes the proposed version, derives patch notes from the blueprint and read-only git, and changes version numbers in project files only with `--bump-files`. `presets`, `migrate`, `rebuild-config` and the pause of `rebuild` keep their confirmations because they run commands or change data outside the blueprint.

## Consequences

Faster, unattended runs. A user who wants session history or version bumps types the argument. Rules resolve-17, extract-7, extract-20, extract-24, release-8, release-10 and release-14 are removed.

## Alternatives considered

Keep the question tool as a shortcut (rejected: it caused the repeated prompt). Remove the answers file (rejected: it is useful for automation and is not a dialog).
