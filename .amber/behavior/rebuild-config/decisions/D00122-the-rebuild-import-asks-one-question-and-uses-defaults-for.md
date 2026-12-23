# D00122 – The rebuild import asks one question and uses defaults for the rest

- Status: superseded by D00124
- Date: 2026-12-22
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: rebuild-config-29, rebuild-config-30, rebuild-config-31, rebuild-config-36, rebuild-config-38

## Context
The configuration asked eight questions, most of them about internals (models per phase, build order, review). The user wants to choose only between "as it was" and a list of detected aspects, and nothing after that.

## Decision
The import asks for the aspects to change. Everything else gets a default, is shown in the summary and can be edited in `rebuild.md`. Old code is not used by default, because the blueprint is meant to be sufficient and the new project should not depend on the old path. The rebuild pauses after the architecture only when the technology is free, because only then is there a new design to look at.

## Consequences
Less control during the import; experts edit `rebuild.md` or pass an answers file.

## Alternatives considered
- Asking for models and pause as before: rejected, the user asked for no further interaction.
- Old code as reference by default: rejected, it needs a second directory in the session.
- Never pausing: rejected, a wrong new architecture is expensive to notice at the end.
