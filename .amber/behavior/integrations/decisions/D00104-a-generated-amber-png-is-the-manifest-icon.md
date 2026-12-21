# D00104 – A generated amber PNG is the manifest icon

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: integrations-5

## Context
The validator reports ICON_MISSING (a directory check that does not change the result). It looks for a file at `.claude-plugin/icon.png`.

## Decision
Add a simple 512x512 PNG at `.claude-plugin/icon.png`, generated with the standard library (amber square with a blueprint frame). No `icon` key in plugin.json is needed.

## Consequences
The warning is gone. The user may replace the file by real artwork; the listing icon is fixed on the first save in the developer portal.

## Alternatives considered
- Leave the warning - rejected: the fix is cheap.
- SVG - rejected: not accepted by the validator.
