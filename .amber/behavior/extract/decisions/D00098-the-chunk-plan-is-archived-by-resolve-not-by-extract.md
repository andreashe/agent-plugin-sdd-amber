# D00098 – The chunk plan is archived by resolve, not by extract

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: extract-19

## Context
`inbox/extract-plan.md` is an inbox report that counts as an open inbox item, and only `resolve` empties the inbox (rule resolve-6). The plan also stores the status of every chunk, which an interrupted `extract` run needs.

## Decision
`extract` never archives the plan. `resolve` archives it with the other extract files once no chunk of the plan is `todo` or `failed`; while chunks are open, the plan stays so that the next `extract` run continues from it.

## Consequences
After the archive, a later `extract` run starts with a fresh plan in which every chunk is `todo`. The summary of `extract` tells the user to run `resolve`.

## Alternatives considered
- `extract` archives the plan itself - rejected: only `resolve` archives inbox content.
- Keep the plan outside the inbox - rejected: the plan format and location are fixed by rule extract-19.
