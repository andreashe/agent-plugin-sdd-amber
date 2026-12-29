# D00135 – Questions and answers share one JSON file for other systems

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: data-68, data-96, api-73, resolve-57, resolve-58, resolve-59, resolve-60, resolve-61

## Context
The user wants a JSON file that a front end can show and answer, and asked whether questions should stay in it with the answers. The proposed place `.amber/input/` does not exist; the questions live in `.amber/inbox/`.

## Decision
`.amber/inbox/request.json` holds every question together with its answer, so one file is enough to show, fill in and check. There are three types: one choice, several choices, free text. Each question names the accepted kinds of answer, among them an own text next to the options, skip and drop. New wishes go into a list in the same file. `questions.md` stays the source of truth and wins when both have an answer.

## Consequences
The file is generated and ignored by git, so the `.gitignore` rule data-68 is replaced. A front end can show an error next to the question. The inbox status file keeps its form.

## Alternatives considered
- A separate file for answers - rejected: the front end would have to join two files, and answers could refer to questions that are gone.
- Extending the inbox status file - rejected: it is a pure view that is overwritten at any time.
