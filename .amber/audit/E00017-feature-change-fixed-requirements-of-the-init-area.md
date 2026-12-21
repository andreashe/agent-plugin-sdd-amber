# E00017 – Fixed requirements of the init area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: init
- Rules: init-F1, init-F2, init-F3
- Decisions: —
- Comparison: —
- Relates to: E00001

## Summary
Adds the literal names, formats and wording that the init area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00017.R1 | The skill is named `init`, is started as `/sdd-amber:init`, can be started only by the user (not by the model), and accepts the optional argument `[project description]`. | — (not stated) | prompt | init-F1 |
| E00017.R2 | The block in `CLAUDE.md` is exactly: `<!-- sdd-amber -->`, then the line `This project uses sdd-amber. Before changing behavior, follow the rules in @.amber/README.md`, then `<!-- /sdd-amber -->`. | — (not stated) | prompt | init-F2 |
| E00017.R3 | The block in `AGENTS.md` is exactly: `<!-- sdd-amber -->`, then the line `This project uses sdd-amber. Before changing behavior, read `.amber/README.md` and follow it.`, then `<!-- /sdd-amber -->`. | — (not stated) | prompt | init-F3 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| init-F1 | The skill is named `init`, is started as `/sdd-amber:init`, can be started only by the user (not by the model), and accepts the optional argument `[project description]`. |
| init-F2 | The block in `CLAUDE.md` is exactly: `<!-- sdd-amber -->`, then the line `This project uses sdd-amber. Before changing behavior, follow the rules in @.amber/README.md`, then `<!-- /sdd-amber -->`. |
| init-F3 | The block in `AGENTS.md` is exactly: `<!-- sdd-amber -->`, then the line `This project uses sdd-amber. Before changing behavior, read `.amber/README.md` and follow it.`, then `<!-- /sdd-amber -->`. |

## Assumptions
None.
