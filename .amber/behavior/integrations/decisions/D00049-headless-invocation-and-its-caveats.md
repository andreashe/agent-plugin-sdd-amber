# D00049 – Headless invocation and its caveats

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: integrations-15, integrations-16

## Context
Verified in B01 (V8): `claude -p "/sdd-amber:<skill> <args>" --output-format json` works (smoke-tested on 2.1.353). `--bare` skips plugin hooks, `-p` starts in manual permission mode, background subagents are waited for at most 10 minutes, and `result` carries only the last turn's text.

## Decision
The documented headless invocation is `claude -p "/sdd-amber:<skill> <args>" --output-format json --allowedTools "Bash(sdd-amber *) …"` with a permission mode that does not wait for a person, run in the project directory with the plugin enabled, never with `--bare`, and with `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` for long runs. Controllers check `is_error` first, then read `.amber/.state/last-run/<skill>.json`, never `result`.

## Consequences
External systems depend on the last-run file, not on the model's final message.

## Alternatives considered
- Use `--bare` for speed – rejected: it disables the plugin's hooks.
