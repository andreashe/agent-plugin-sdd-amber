# D00128 – Flows are shown as Mermaid diagrams

- Status: accepted
- Date: 2026-12-23
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: docs-14, docs-17, docs-18, docs-20

## Context

The documentation used ASCII diagrams only. The user asked for Mermaid diagrams that show the phases, the loops and which skill is started internally, and for horizontal diagrams of two quick starts in the README.

## Decision

docs-17 replaces docs-14: flows are Mermaid flowcharts. Folder trees and data layouts stay plain text. docs-18 adds left-to-right diagrams to the quick starts for a new and an existing project; docs-20 adds one for the rebuild and short skill names in all diagrams.

## Consequences

GitHub and most editors with a Markdown preview render the diagrams; a plain terminal shows their source text.

## Alternatives considered

- Keep ASCII diagrams: rejected, loops and branches are hard to read in them.
- Image files: rejected, they cannot be reviewed as text and become outdated unnoticed.
