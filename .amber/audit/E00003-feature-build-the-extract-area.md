# E00003 – Build the extract area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: extract
- Rules: extract-1, extract-2, extract-3, extract-4, extract-5, extract-6, extract-7, extract-8, extract-9, extract-10, extract-11, extract-12, extract-13, extract-14, extract-15, extract-16, extract-17, extract-18, extract-19, extract-20, extract-21, extract-22, extract-23, extract-24, extract-25, extract-26, extract-27
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the extract area of the plugin: the skill `/sdd-amber:extract` reconstructs a blueprint for a project developed without sdd-amber, without inheriting accidental or bad choices.

## Business reason
Accidental or bad choices of the old code must not become requirements, and a cheap model will misclassify some items, so a person decides. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00003.R1 | Extraction writes every finding to the inbox and never writes into a `spec.md`. | see business reason | prompt | extract-1 |
| E00003.R2 | Every finding is classified as intended, unclear or suspicious and carries evidence (file and line, session date, or 'none'). | see business reason | prompt | extract-2 |
| E00003.R3 | A finding carries a reason when the evidence states or clearly implies one, and marks a concluded reason as derived. | see business reason | prompt | extract-3 |
| E00003.R4 | For important intended rules, especially interfaces, extraction proposes behavior tests as findings of type test proposal. | see business reason | prompt | extract-4 |
| E00003.R5 | Every finding block follows the finding format of the inbox. | see business reason | prompt | extract-5 |
| E00003.R6 | Git history is read only through read-only commands and only commit messages that clearly state intent are used. | see business reason | prompt | extract-6 |
| E00003.R7 | Before reading session history the skill explains that the folder lies outside the project and asks for consent; the argument `--no-history` skips this source without asking. | see business reason | prompt | extract-7 |
| E00003.R8 | Only messages typed by the human are extracted from session history; tool results, subagent conversations and generated content are skipped. | see business reason | prompt | extract-8 |
| E00003.R9 | Extracted messages are written to `.amber/.state/history/`, never to the inbox, in files no larger than the configured chunk size. | see business reason | prompt | extract-9 |
| E00003.R10 | Values that look like credentials (long random tokens, `key=`, `token=` or `password=` assignments, private-key blocks) are masked in extracted history. | see business reason | prompt | extract-10 |
| E00003.R11 | The extractor never copies credentials into findings. | see business reason | prompt | extract-11 |
| E00003.R12 | Every extracted message keeps its session date, and messages longer than 4,000 characters are cut. | see business reason | prompt | extract-12 |
| E00003.R13 | The transcript of a session is located by an explicit transcript path first, then by searching for the session ID in all project folders, and only then by the documented encoding of the project path. | see business reason | prompt | extract-13 |
| E00003.R14 | Records that cannot be interpreted are skipped and counted; when nothing can be interpreted, the command reports an unknown format with exit code 3 and extraction continues without this source. | see business reason | prompt | extract-14 |
| E00003.R15 | The skill warns that old sessions are deleted after the retention period and suggests raising it, without editing the user's settings file. | see business reason | prompt | extract-15 |
| E00003.R16 | The file list comes from the repository's tracked files when the project is a git repository, otherwise from a directory walk. | see business reason | prompt | extract-16 |
| E00003.R17 | Binary files, files larger than 1 MB, lock files, dependency and build folders, `.amber/` and the files matching the configured exclude patterns are never inventoried. | see business reason | prompt | extract-17 |
| E00003.R18 | Files are grouped into chunks of at most the configured chunk size (default 50,000 estimated tokens); a single larger file becomes several chunks by line range. | see business reason | prompt | extract-18 |
| E00003.R19 | The chunk plan is written to `inbox/extract-plan.md` as a table with chunk ID, files, estimated tokens, likely area, status and content hash. | see business reason | prompt | extract-19 |
| E00003.R20 | The skill proposes areas and creates the confirmed ones that do not exist yet. | see business reason | prompt | extract-20 |
| E00003.R21 | Each chunk is analyzed by its own extractor agent that writes `inbox/extract-<chunk-id>.md`; at most the configured number of agents (default 4) run at the same time. | see business reason | prompt | extract-21 |
| E00003.R22 | The main conversation receives only each agent's short result, never the findings. | see business reason | prompt | extract-22 |
| E00003.R23 | After each agent the chunk is marked done or failed in the plan. | see business reason | prompt | extract-23 |
| E00003.R24 | Before starting agents the skill tells the user the number of chunks, the estimated input tokens and the model, and asks for confirmation when there are more than 20 chunks. | see business reason | prompt | extract-24 |
| E00003.R25 | Extracting for one area processes only the chunks whose likely area is that area. | see business reason | prompt | extract-25 |
| E00003.R26 | A later run keeps done chunks whose content hash is unchanged and processes only new, changed, todo and failed chunks. | see business reason | prompt | extract-26 |
| E00003.R27 | A chunk whose agent fails twice stays failed and is listed in the summary. | see business reason | prompt | extract-27 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| extract-1 | Extraction writes every finding to the inbox and never writes into a `spec.md`. |
| extract-2 | Every finding is classified as intended, unclear or suspicious and carries evidence (file and line, session date, or 'none'). |
| extract-3 | A finding carries a reason when the evidence states or clearly implies one, and marks a concluded reason as derived. |
| extract-4 | For important intended rules, especially interfaces, extraction proposes behavior tests as findings of type test proposal. |
| extract-5 | Every finding block follows the finding format of the inbox. |
| extract-6 | Git history is read only through read-only commands and only commit messages that clearly state intent are used. |
| extract-7 | Before reading session history the skill explains that the folder lies outside the project and asks for consent; the argument `--no-history` skips this source without asking. |
| extract-8 | Only messages typed by the human are extracted from session history; tool results, subagent conversations and generated content are skipped. |
| extract-9 | Extracted messages are written to `.amber/.state/history/`, never to the inbox, in files no larger than the configured chunk size. |
| extract-10 | Values that look like credentials (long random tokens, `key=`, `token=` or `password=` assignments, private-key blocks) are masked in extracted history. |
| extract-11 | The extractor never copies credentials into findings. |
| extract-12 | Every extracted message keeps its session date, and messages longer than 4,000 characters are cut. |
| extract-13 | The transcript of a session is located by an explicit transcript path first, then by searching for the session ID in all project folders, and only then by the documented encoding of the project path. |
| extract-14 | Records that cannot be interpreted are skipped and counted; when nothing can be interpreted, the command reports an unknown format with exit code 3 and extraction continues without this source. |
| extract-15 | The skill warns that old sessions are deleted after the retention period and suggests raising it, without editing the user's settings file. |
| extract-16 | The file list comes from the repository's tracked files when the project is a git repository, otherwise from a directory walk. |
| extract-17 | Binary files, files larger than 1 MB, lock files, dependency and build folders, `.amber/` and the files matching the configured exclude patterns are never inventoried. |
| extract-18 | Files are grouped into chunks of at most the configured chunk size (default 50,000 estimated tokens); a single larger file becomes several chunks by line range. |
| extract-19 | The chunk plan is written to `inbox/extract-plan.md` as a table with chunk ID, files, estimated tokens, likely area, status and content hash. |
| extract-20 | The skill proposes areas and creates the confirmed ones that do not exist yet. |
| extract-21 | Each chunk is analyzed by its own extractor agent that writes `inbox/extract-<chunk-id>.md`; at most the configured number of agents (default 4) run at the same time. |
| extract-22 | The main conversation receives only each agent's short result, never the findings. |
| extract-23 | After each agent the chunk is marked done or failed in the plan. |
| extract-24 | Before starting agents the skill tells the user the number of chunks, the estimated input tokens and the model, and asks for confirmation when there are more than 20 chunks. |
| extract-25 | Extracting for one area processes only the chunks whose likely area is that area. |
| extract-26 | A later run keeps done chunks whose content hash is unchanged and processes only new, changed, todo and failed chunks. |
| extract-27 | A chunk whose agent fails twice stays failed and is listed in the summary. |

## Assumptions
None.
