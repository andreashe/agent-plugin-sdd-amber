# D00089 – Hook subcommands skip the command registry and the shell launcher decides from the process environment

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-14, hooks-6, hooks-9

## Context
A hook runs on every tool call. Loading all command modules and the argument parser costs about 100 ms per call. The shell cannot parse the hook input JSON, so it cannot read its `cwd` field.

## Decision
`python -m sdd_amber hook <name>` is routed from `__main__.py` straight to `hooks.dispatch`; the registry entries under `hook` exist for `--help` and in-process calls. The shell fast path walks up from `$CLAUDE_PROJECT_DIR` and from `$PWD` (the hook's working directory); Python walks up from the input `cwd`, then `CLAUDE_PROJECT_DIR`, then the current directory. The launcher also avoids forks (no `cygpath`, no subshell for the plugin path) and relies on Git Bash converting a POSIX-style `PYTHONPATH`. `SDD_AMBER_PYTHON_CANDIDATES` (`|`-separated, in the `.cmd` launcher a single command) replaces the interpreter list and is meant for tests only.

## Consequences
A session whose input `cwd` lies in a blueprint that neither `CLAUDE_PROJECT_DIR` nor `$PWD` reaches is ignored by the fast path. Claude Code starts hooks in the session directory, so this does not occur in practice.

## Alternatives considered
- Parse `cwd` with sed or grep in shell – rejected: fragile with escaped backslashes and quotes, and costs a fork.
- Always start Python and decide there – rejected: breaks the 50 ms budget of rule hooks-9.
