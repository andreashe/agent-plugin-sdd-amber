# Extract

<!-- amber:area id=extract -->

## Purpose
The skill `/sdd-amber:extract` reconstructs a blueprint for a project developed without sdd-amber, without inheriting accidental or bad choices. It produces classified findings in the inbox and never writes into a spec.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| extract-1 | Extraction writes every finding to the inbox and never writes into a `spec.md`. | implemented | unreleased | test | D00130 |
| extract-2 | Every finding is classified as intended, unclear or suspicious and carries evidence (file and line, session date, or 'none'). | implemented | unreleased | review | — |
| extract-3 | A finding carries a reason when the evidence states or clearly implies one, and marks a concluded reason as derived. | implemented | unreleased | review | — |
| extract-4 | For important intended rules, especially interfaces, extraction proposes behavior tests as findings of type test proposal. | implemented | unreleased | review | — |
| extract-5 | Every finding block follows the finding format of the inbox. | implemented | unreleased | review | — |
| extract-6 | ~~Git history is read only through read-only commands and only commit messages that clearly state intent are used.~~ | removed | — | test | D00141 |
| extract-7 | ~~Before reading session history the skill explains that the folder lies outside the project and asks for consent; the argument `--no-history` skips this source without asking.~~ | removed | — | test | D00111 |
| extract-8 | Only messages typed by the human are extracted from session history; tool results, subagent conversations and generated content are skipped. | implemented | 0.1.0 | test | — |
| extract-9 | Extracted messages are written to `.amber/.state/history/`, never to the inbox, in files no larger than the configured chunk size. | implemented | 0.1.0 | test | — |
| extract-10 | Values that look like credentials (long random tokens, `key=`, `token=` or `password=` assignments, private-key blocks) are masked in extracted history. | implemented | 0.1.0 | test | — |
| extract-11 | The extractor never copies credentials into findings. | implemented | 0.1.0 | test | — |
| extract-12 | Every extracted message keeps its session date, and messages longer than 4,000 characters are cut. | implemented | 0.1.0 | test | — |
| extract-13 | The transcript of a session is located by an explicit transcript path first, then by searching for the session ID in all project folders, and only then by the documented encoding of the project path. | implemented | 0.1.0 | test | D00054 |
| extract-14 | Records that cannot be interpreted are skipped and counted; when nothing can be interpreted, the command reports an unknown format with exit code 3 and extraction continues without this source. | implemented | 0.1.0 | test | — |
| extract-15 | The skill warns that old sessions are deleted after the retention period and suggests raising it, without editing the user's settings file. | implemented | unreleased | review | — |
| extract-16 | The file list comes from the repository's tracked files when the project is a git repository, otherwise from a directory walk. | implemented | 0.1.0 | test | — |
| extract-17 | Binary files, files larger than 1 MB, lock files, dependency and build folders, `.amber/` and the files matching the configured exclude patterns are never inventoried. | implemented | 0.1.0 | test | — |
| extract-18 | Files are grouped into chunks of at most the configured chunk size (default 50,000 estimated tokens); a single larger file becomes several chunks by line range. | implemented | 0.1.0 | test | — |
| extract-19 | The chunk plan is written to `inbox/extract-plan.md` as a table with chunk ID, files, estimated tokens, likely area, status and content hash. | implemented | 0.1.0 | test | — |
| extract-20 | ~~The skill proposes areas and creates the confirmed ones that do not exist yet.~~ | removed | — | test | D00111 |
| extract-21 | Each chunk is analyzed by its own extractor agent that writes `inbox/extract-<chunk-id>.md`; at most the configured number of agents (default 4) run at the same time. | implemented | unreleased | review | — |
| extract-22 | The main conversation receives only each agent's short result, never the findings. | implemented | unreleased | review | — |
| extract-23 | After each agent the chunk is marked done or failed in the plan. | implemented | 0.1.0 | test | — |
| extract-24 | ~~Before starting agents the skill tells the user the number of chunks, the estimated input tokens and the model, and asks for confirmation when there are more than 20 chunks.~~ | removed | — | test | D00111 |
| extract-25 | Extracting for one area processes only the chunks whose likely area is that area. | implemented | 0.1.0 | test | — |
| extract-26 | A later run keeps done chunks whose content hash is unchanged and processes only new, changed, todo and failed chunks. | implemented | 0.1.0 | test | — |
| extract-27 | A chunk whose agent fails twice stays failed and is listed in the summary. | implemented | unreleased | review | — |
| extract-28 | Session history is read only when the user typed the argument `--history`; the skill never asks about it. | implemented | 0.1.0 | test | D00111 |
| extract-29 | Areas that the chunks suggest and that do not exist yet are created without asking, and the cost notice never needs a confirmation. | implemented | 0.1.0 | test | D00111 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| extract-F1 | ~~The skill is named `extract`, is started as `/sdd-amber:extract`, can be started only by the user, and accepts the optional arguments `[area] [--no-history]`.~~ | removed | — | test | build-instructions-v2.md section 5.0 and 5.3; D00141 |
| extract-F2 | The skill is named `extract`, is started as `/sdd-amber:extract`, can be started only by the user, and accepts the optional arguments `[area] [--history]`. | implemented | unreleased | test | build-instructions-v2.md section 5.0 and 5.3; D00141 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| extract-1, extract-2, extract-3, extract-4, extract-5, extract-6 | Accidental or bad choices of the old code must not become requirements, and a cheap model will misclassify some items, so the stronger resolver decides about them. | stated | D00130 |
| extract-7, extract-8, extract-9, extract-10, extract-11, extract-12, extract-13, extract-14, extract-15 | Transcripts can hold secrets and live outside the project, and old sessions are deleted after a retention period. | stated | D00054 |
| extract-16, extract-17, extract-18, extract-19, extract-20, extract-21, extract-22, extract-23, extract-24 | A large repository must not overflow the context window, and an interrupted run must continue. | stated | D00025 |
| extract-25, extract-26, extract-27 | Partial and repeated extraction must be cheap and must not redo finished work. | derived | D00025 |
| extract-F1 | Skill name, access and arguments are user mandates. | stated | D00025 |
| extract-28, extract-29 | Reading history outside the project needs consent, which an argument gives without a dialog. | stated | D00111 |
| extract-F2 | Private sessions are read only when the user asks for it in the call. | derived | D00141 |

## Out of scope
Turning findings into specs (that is `resolve`), reading the whole project in the main conversation, and editing the user's Claude Code settings.

## Open points
None.
