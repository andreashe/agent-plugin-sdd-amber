# E00045 – Charts and coverage guide in the documentation

- Kind: feature
- Date: 2026-12-23
- Source: prompt
- Areas: docs
- Rules: docs-17, docs-18, docs-19, docs-20
- Decisions: D00128
- Comparison: —
- Relates to: —

## Summary
Adds graphical charts of the processes and a guide to requirement coverage.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00045.R1 | Processes with stages, repetitions and automatically started skills are drawn as graphical charts in the documentation. | — (not stated) | prompt | docs-17 |
| E00045.R2 | The entry page draws the steps for beginning a fresh project and for adopting a grown one from left to right. | — (not stated) | prompt | docs-18 |
| E00045.R3 | Developers of connected systems can look up how to determine the coverage of requests. | — (not stated) | prompt | docs-19 |
| E00045.R4 | The entry page draws the renewal of software on other foundations as well, and charts label steps with brief names. | — (not stated) | prompt | docs-20 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| docs-17 | Documentation keeps sentences short and uses concrete examples; flows with phases, loops or skills that start each other are shown as Mermaid flowcharts, while folder trees and data layouts stay plain text. |
| docs-18 | In the root `README.md` the quick starts for a new and for an existing project each have a left-to-right Mermaid diagram of their steps. |
| docs-19 | The integration documentation has a page that shows how another system finds out which requirements are covered by rules, built and proven by tests. |
| docs-20 | The quick start for a rebuild in the root `README.md` has a left-to-right Mermaid diagram too, and all diagrams name skills by their short name, for example `init`, without the prefix `/sdd-amber:`. |

## Assumptions
None.
