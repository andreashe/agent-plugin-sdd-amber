# D00016 – Project commands are argument lists and run only when trusted

- Status: superseded by D00138
- Date: 2026-12-21
- Version: 0.1.0
- Origin: user
- Supersedes: —
- Rules: api-18, api-F5, data-58

## Context
Shell strings break on Windows and with unusual file names, and a blueprint cloned from somewhere else must not be able to run commands silently through hooks.

## Decision
All commands in `amber.json` are argument lists, run without a shell. `testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand` and `apiExportCommand` run only if the SHA-256 hash of their canonical JSON equals the hash in `.amber/.state/trust.json`. The hash is stored by `sdd-amber trust` and by the skills `init`, `presets` and `rebuild` after the user has seen and confirmed the commands.

## Consequences
Hooks skip untrusted commands silently, skills stop and explain, and the SessionStart line says so. Every fresh clone needs one confirmation.

## Alternatives considered
- Run commands as soon as they are configured – rejected: a cloned blueprint could execute code silently (section 13.1, row 3.11).
- Shell command strings – rejected: quoting bugs and shell injection through file names.
