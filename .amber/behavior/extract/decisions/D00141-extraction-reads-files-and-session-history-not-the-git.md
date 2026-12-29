# D00141 – Extraction reads files and session history, not the git history

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: extract-6, extract-F1, extract-F2

## Context
An early rule described how commit messages are read. No step of the extraction ever reads them: the reading agents have no shell. The history of past sessions is read only when it is asked for, but the fixed call still named the opposite argument.

## Decision
The rule about commit messages is dropped. The call is recorded with the argument `--history`.

## Consequences
Reasons that stand only in commit messages are not recovered. They can be written into the inbox by hand.

## Alternatives considered
- Build the reading of commit messages: rejected, session history and comments already give the reasons, and nobody asked for it.
