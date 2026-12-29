# D00147 – The documentation rules follow the pages as they are

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: docs-6, docs-23, design-3

## Context
Diagrams have been Mermaid flowcharts since D00128, but a design rule still asked for ASCII diagrams. Another rule asked for an example on every integration page, also on lists of links and tables of errors.

## Decision
The rule about ASCII diagrams is dropped, D00128 covers the topic. Examples are required on pages that describe a command, a file or a scenario.

## Consequences
Index pages, the schema list and the troubleshooting table need no artificial example.

## Alternatives considered
- Add an example to every page: rejected, it would only make link lists longer.
