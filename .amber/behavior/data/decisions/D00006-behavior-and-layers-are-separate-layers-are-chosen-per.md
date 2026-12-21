# D00006 – Behavior and layers are separate; layers are chosen per rebuild

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: data-12, data-F7

## Context
Appearance, wording, technology and operations can change without the behavior changing, and users want to keep some of them and set others free at rebuild time.

## Decision
Behavior (areas) is always carried over in a rebuild. Layers (`design`, `tech`, `copy`, `operations`, `docs`, `linting`, plus project-specific ones) are always recorded, and the user chooses per layer: keep or free. A layer set to free is not deleted; its old rules and decisions are copied as history and superseded through normal decision records.

## Consequences
'There is a delete button' is behavior; 'the delete button is red' is design. Rebuild-config asks one question per layer. Free layers keep their reasons and shortcuts visible.

## Alternatives considered
- Start a free layer empty – rejected: loses the reasons and the shortcuts and breaks decision ID continuity (section 13.2).
