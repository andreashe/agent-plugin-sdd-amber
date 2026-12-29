# E00048 – Hooks announce changes too

- Kind: feature-change
- Date: 2026-12-29
- Source: prompt
- Areas: hooks, integrations
- Rules: hooks-71, integrations-29
- Decisions: D00136
- Comparison: —
- Relates to: E00047

## Summary
The bans on network use for hooks and for the whole plugin make room for the delivery of changed documents.

## Business reason
Follow-up of the delivery feature: two remaining rules contradicted it. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00048.R1 | Changes written during a session are announced as well, while the plugin otherwise stays offline. | see business reason | prompt | hooks-71, integrations-29 |

## Readiness
Path A, checked by Claude. Defaults taken: the JSON file lies in the inbox folder because that is where the questions are; a target is off unless switched on; a receiver gets the latest state, not every intermediate one.

## Derived rules
| Rule | Text when recorded |
|---|---|
| hooks-71 | A hook never calls a model, uses the network only to deliver notifications after its own work, never performs a git write operation and never writes outside `.amber/.state/`, except that the lint step runs the project's formatter on the edited file. |
| integrations-29 | The plugin never installs anything and makes no network request except the delivery of notifications. |

## Assumptions
None.
