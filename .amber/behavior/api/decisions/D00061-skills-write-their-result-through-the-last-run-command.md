# D00061 – Skills write their result through the last-run command

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: api-63

## Context
Section 8.6 requires every skill to write `.amber/.state/last-run/<skill>.json` at its end (api-16), and skills cannot write JSON files themselves because only the command line writes generated files. The command-line list of section 8.4 names no command for it.

## Decision
A command `sdd-amber last-run --skill <name> --result ok|partial|blocked|stopped (--summary <text> | --summary-file <path>) [--changed <refs>] [--questions <refs>] [--started-at <time>]` validates the result and the references, takes the next action from the project status, writes the file atomically and refreshes `.amber/status.json`. References may be separated by blanks or commas. Invalid input exits with 2 and writes nothing. It is a new rule, api-63; the list of subcommands in api-F4 gains this one entry.

## Consequences
Skills end with one call that cannot produce an invalid file. The subcommand list of api-F4 is extended by `last-run`; that fixed requirement needs a wording update by the user.

## Alternatives considered
- Let skills write the JSON with the file tools: rejected, because the document would not be validated and the next action would be guessed.
- Fold the call into `status --write`: rejected, because the status command has no knowledge of the skill's result.
