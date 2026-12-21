# D00094 – The guard judges shell commands by their write targets and treats unknown git subcommands as writes

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-60, hooks-56, hooks-59

## Context
Section 6.5 asks the guard to deny a shell command that names a protected path and contains a writing construct. Taken literally, `cp tests/a.py /tmp/` or `python tests/run.py > /dev/null` would be denied, and during a run every project path is protected for the main conversation, so nearly every command with a redirection would be denied.

## Decision
The guard reads the command into simple commands (quotes, escapes, chains, subshells, substitutions, here-documents, wrappers such as `env`, `command`, `bash -c`, `eval`, `find -exec`) and judges the write targets of each writing construct with the same policies as the file tools: redirection targets, `tee` files, `sed -i`/`perl -i` files, `rm`/`rmdir`/`unlink` operands, `mv` sources and destinations, `cp`/`install`/`ln` destinations (a destination folder means destination/source name), `touch`, `truncate`, `dd of=` and `find -delete`. Removing or moving a folder is denied when the folder contains a protected area or an existing protected file. Git subcommands are classified by a list of read-only commands plus option checks for `branch`, `tag`, `remote`, `config`, `stash` and others; every other subcommand, including aliases and `ls-remote` (contacts a remote), counts as a write. The old code is "named" when a word resolves into it or contains its path; searching a folder that contains the old code with `Grep` or `Glob` is denied as well.

## Consequences
Fewer false denials and the same protection for the cases the guard can see. Writes by programs (`python -c`, build tools), variables and aliases stay invisible; the fingerprint and hash gates catch them.

## Alternatives considered
- Any protected path anywhere in the text plus any writing word – rejected: denies reading commands and blocks the orchestrator during a run.
- Allow unknown git subcommands – rejected: an alias could hide `commit` or `push`.
