# D00065 – The amber home folder is overridable with SDD_AMBER_HOME

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: presets-1

## Context
Tests and users need to point the plugin at another folder for user presets without touching the real home directory.

## Decision
The folder of user presets is `<amber home>/presets/`. The amber home is the value of the environment variable `SDD_AMBER_HOME` when it is set, otherwise `~/.amber`. The variable replaces `~/.amber` as a whole, not the user's home directory.

## Consequences
Tests set the variable to a temporary folder. The documentation names the variable next to `~/.amber/presets/`.

## Alternatives considered
- Override the user's home directory: rejected, it would also move unrelated folders.
- No override: rejected, tests could not isolate the user source.
