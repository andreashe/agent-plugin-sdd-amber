# D00138 – Settings in amber.json are trusted, there is no confirmation command

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: user
- Supersedes: D00016, D00134
- Rules: api-74, api-75, api-76, api-77, api-F11, api-F12, notify-14, hooks-72, hooks-73, implement-28, implement-29, init-28, presets-29, rebuild-63, status-33, status-34, status-35, docs-21, docs-22

## Context
A confirmation, stored as a hash per checkout, was needed before project commands ran or notifications left the machine. The user considers the settings file itself sufficient: only trusted code owners change it, and every change is reviewed before it is merged.

## Decision
The content of `amber.json` is trusted. Project commands are used as soon as they are set, and switched-on notification targets are delivered to at once. The confirmation command, its stored hash and its two JSON documents are gone, and so is the matching next action. Commands stay argument lists that run without a shell. Setup commands and file copies of a preset still need the user's agreement, because they install tools.

JSON documents keep the fields that reported the confirmation (`trusted`, `trust`, `trustRequired`) with the confirmed state, because fields are never removed within a schema version. The answer `trustCommands` is accepted and ignored.

## Consequences
Fresh clones, hosted agents and pipelines work without an extra step. Whoever can change `amber.json` decides which commands run on the machines of everyone who uses the checkout and where project data is sent. The protection is the review of changes to that file, for example with a code owner rule and branch protection. A cloned foreign project must be read before it is opened with the plugin. Scripts that still call the removed command get a usage error and must drop the call.

The parts about trust in D00059, D00107, D00108 and D00118 no longer apply; the rest of these decisions stays.

## Alternatives considered
- Keep the confirmation - rejected by the user: a second confirmation of a reviewed change adds work without protection.
- A setting that switches the confirmation off - rejected: it would live in the same file it is supposed to protect.
- Keep the command without effect - rejected by the user: the option is to be removed.
