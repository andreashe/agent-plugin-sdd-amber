# Club Manager

## What and why
Club Manager keeps the member list, yearly fees and events of a small sports club. It is used by the treasurer and the board. It replaces a spreadsheet and the manual bank transfers.

## Areas
| Area | Description | Keywords |
|---|---|---|
| data | The domain model and the data that must survive. | entity, database, migration |
| api | Interfaces the software offers. | REST, CLI, export, file format |
| integrations | External things the software uses. | service, command, env var |
| members | Who is a member and how membership changes. | join, leave, family, address |
| fees | What members pay and when. | fee, discount, billing, bank export |
| events | Club events and who takes part. | event, signup, capacity, waiting list |

## Cross-cutting behavior
Optional: roles and permissions, non-functional requirements that span areas.
