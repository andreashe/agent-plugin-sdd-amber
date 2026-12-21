# D00086 – Assumptions are counted as files that changed during the run

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: implement-12

## Context
The agents write `inbox/implement-assumption-<date>.md`; the CLI must count assumptions without a fixed file format.

## Decision
At the start the CLI records a hash of every existing assumption file. At every state change a file counts as this run's assumption when it is new or its hash changed; the counted file names are kept in the state (`assumptions`, they only grow) and appear in `progress.json` (`counts.assumptions`), `status` and the final summary. The number counts files, not single assumptions.

## Consequences
Two assumptions in the same file count once; an archived assumption file stays counted.

## Alternatives considered
- Counting `## ` headings: rejected, the format is written by the skill instructions and may change.

