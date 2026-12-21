# D00055 – Hooks are shell-form with a quoted absolute launcher path

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-F1, hooks-F2

## Context
Verified in B01: on Windows hooks run in Git Bash (forward-slash plugin root) or PowerShell; the exec form needs a real executable, so a `.cmd` file cannot be used; in PowerShell a command beginning with a quoted string is a parse error, which is non-blocking and never exit code 2.

## Decision
`hooks/hooks.json` uses `"command": "\"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber\" hook <name>"` without `args` and without a `shell` field. Native Windows without Git Bash stays unsupported and silently harmless.

## Consequences
The same file works in `sh` and Git Bash.

## Alternatives considered
- Exec form with `sdd-amber.cmd` – rejected: needs a real executable.
