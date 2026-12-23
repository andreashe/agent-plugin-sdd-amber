# D00025 – Extracted items go to the inbox, never directly into a spec

- Status: superseded by D00130
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: extract-1

## Context
A cheap model reading old code will misclassify some items, and accidental or bad choices must not become requirements.

## Decision
`extract` writes every finding (classified intended, unclear or suspicious, with evidence) to the inbox. Nothing is written into a `spec.md` directly; `resolve` turns findings into questions and, after the user answers, into specs and decisions. Session history output goes to `.amber/.state/history/`, not to the inbox.

## Consequences
Large projects still produce many questions; bundling and the per-round limit bound the workload. Extracted rules without tests are written as `implemented` and shown as 'without test'.

## Alternatives considered
- Write confirmed-looking items straight into specs – rejected: the human stays in the loop for meaning.
- Put session history in the inbox – rejected: transcripts may contain secrets and the inbox is committed (section 13.2).
