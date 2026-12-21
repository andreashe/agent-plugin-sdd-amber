# D00045 – Minimum Claude Code version is 2.1.353 and the manifest declares it

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: integrations-5, integrations-6, docs-9

## Context
Verified in B01 (V7): the documentation states no single minimum version for everything the plugin uses. The `engines` field is supported from 2.1.323; no introduction version could be found for several features. Everything was tested with Claude Code 2.1.353.

## Decision
The minimum supported Claude Code version is 2.1.353, the tested version. The manifest declares `"engines": { "claude-code": ">=2.1.353" }`. `README.md` and `docs/user/configuration.md` state it.

## Consequences
Older versions are refused by Claude Code. Raising or lowering the floor later is a one-line change.

## Alternatives considered
- Declare `>=2.1.323` (the version that introduced `engines`) – rejected by the user: earlier introduction versions of the other features are not findable, so only the tested version is safe.
