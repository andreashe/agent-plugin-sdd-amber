# D00043 – AskUserQuestion limits drive the batching rules

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: resolve-46, resolve-47

## Context
Verified in B01 (V3): the question tool accepts 1–4 questions per call and 2–4 options per question, headers up to 12 characters, labels of 1–5 words, and adds a free-text 'Other' automatically. It is unavailable in subagents, denied in `dontAsk` mode, and in headless runs only offered with a permission host.

## Decision
The batching rules of every skill use exactly these limits. A skill never calls the question tool when `--answers <file>` is given or the run is headless; it reads the answers file instead. Questions are never asked from subagents.

## Consequences
Long lists are shown as numbered text. Headless runs depend on answers files.

## Alternatives considered
- Assume larger limits – rejected: the documented limits are binding.
