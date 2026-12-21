# D00054 – History extraction finds transcripts by hook path, session ID or documented encoding

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: extract-13

## Context
Verified in B01 (V6): the transcript folder name encoding is documented, but the record format is explicitly internal and unstable.

## Decision
`history-extract` accepts an explicit transcript path first (from a hook's `transcript_path` or the user), then searches `*/<session-id>.jsonl` under the Claude config directory's `projects/` folder, then falls back to the documented encoding of the project path. Parsing stays defensive: unknown records are skipped and counted, and no assumption is made about field names.

## Consequences
The command reports an unknown format (exit code 3) instead of failing when nothing can be interpreted.

## Alternatives considered
- Reconstruct the encoded folder name only – rejected: fragile.
