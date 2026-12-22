# D00115 – Failed commands are logged and the inbox status can exit zero

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: api-64, api-65

## Context

During `resolve` Claude Code showed "1 failed" for shell commands and nothing explained it. The cause: `inbox status` exits 10 or 11 on purpose when a question waits or when `resolve` should run; Claude Code shows every non-zero exit as a failure. Other failures (a refused precondition, a validation error) left no trace either.

## Decision

`inbox status` gets the option `--exit-zero`: it then exits 0 whenever the command itself worked; the state is in the output. Skills use it. The exit codes 10 and 11 stay for scripts without the option. Every command that exits non-zero appends one line (time, command, arguments, exit code, first message line) to `.amber/.state/errors.jsonl`.

## Consequences

No false "failed" marks from skills. Real failures can be looked up in one file. The file is local state and not committed.

## Alternatives considered

Change the default exit codes (rejected: documented contract for integrations). Log only internal errors (rejected: refused preconditions are the interesting ones).
