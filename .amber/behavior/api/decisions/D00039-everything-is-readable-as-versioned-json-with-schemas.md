# D00039 – Everything is readable as versioned JSON with schemas, references use one format, and every step can be driven from outside

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: api-38, api-42, api-44, api-F3, api-F7

## Context
Other systems (dashboards, ticket systems, CI jobs, bots) must be able to read and control the plugin without a human editing Markdown.

## Decision
Generated JSON files (`status.json`, `inbox/status.json`, `audit/index.json`, `progress.json`), `--json` output of the commands, one reference format (`rule:fees-7`, `decision:D00003`, …), JSON Schemas for every document, and deterministic CLI actions form the machine interface. Skills can be started headless with `--answers` files. Markdown formats stay fixed and are parsed by the CLI; JSON views are versioned and only get new fields within a version.

## Consequences
Rules, decisions and events are never written from outside directly. Format changes raise `formatVersion` and `migrate` converts them.

## Alternatives considered
- Make Markdown the only interface – rejected: not stable for programs.
- A single `docs/developer/machine-interface.md` page – replaced by a dedicated integration folder (section 13.1).
