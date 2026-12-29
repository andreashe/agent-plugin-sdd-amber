---
name: resolve
description: Processes the sdd-amber inbox in rounds - takes over requests.md, decides findings, notes and features itself and writes them into specs, decisions and audit events. Asks only what nobody but the user can know. Builds nothing.
when_to_use: When the inbox has notes, requests, extract or review findings, or answered questions. Also when the status says run-resolve or answer-questions, or after the user wrote wishes into .amber/inbox/requests.md.
disable-model-invocation: false
allowed-tools: Bash(sdd-amber *)
---

# resolve — process the inbox

## The most important rules (keep them even after compaction)
- **First action:** `sdd-amber preflight --skill resolve --json`. Then **always** `sdd-amber inbox take-requests --json` before anything else.
- **Order of a round:** take over requests → apply answered questions → settle the rest of the inbox → archive → report. Either step may have nothing to do.
- **All writing of inbox content is done by `sdd-amber:amber-resolver` agents**, and reading by them and by the reviewer of the wish check (model alias `models.resolve` from preflight as the Agent tool's `model` parameter; `inherit` → omit it). Run them **one at a time** (they share `questions.md`, indexes and the audit counter). You never read inbox files, findings or specs into this conversation and never ask an agent for file contents; you only see its short result.
- **Resolve builds nothing.** Features are clarified (atomic requirements, readiness check, defaults, questions) and written as `planned` rules; `/sdd-amber:implement` builds them (it also starts this skill itself when wishes wait; then finish normally, without building). Features that need no question are applied in the same round **without confirmation** (unless `resolve.confirmFeatures` is true in `amber.json`).
- **You never number questions or archive by hand:** `sdd-amber inbox number` assigns `Q?` → `Q<n>`; `sdd-amber inbox archive` archives. Nothing in `inbox/archive/` is read by anyone.
- **Never ask in the conversation.** The inbox is the dialog: new questions are written to `.amber/inbox/questions.md` and the user answers there (`Answer:` line) between two runs. Never call the question tool and never ask in plain text. Findings from `extract` never lead to a question: the resolver settles all of them. For everything else it decides too and writes a question only for a fact or literal text nobody but the user can know. Never send a resolver back to ask more.
- **Answers file:** `--answers <path>` (schema `templates/schemas/answers-resolve.schema.json`: `answers` = list of `{question, keys | none | text | other | skip | drop}`) is an optional second input channel: apply it through `inbox answer`; unanswered questions stay.
- A refused permission to run `sdd-amber` is an operator error: say so clearly (allow `Bash(sdd-amber *)` permanently) and stop. Never perform git write operations.

## Step 0 — preflight and take-over
1. `sdd-amber preflight --skill resolve --json`: no blueprint → stop, point to `/sdd-amber:init`; `needs-migrate` → `/sdd-amber:migrate`; `too-new` → update the plugin; `referenceBlock.rulebookImport` false → read `.amber/README.md`. Remember `models.resolve`. A rebuild or implement run in progress (`run.inProgress`) → say so and stop; the run owns the blueprint.
2. `sdd-amber phase step take-requests`, then `sdd-amber inbox take-requests --json` (a pending `requests.md` becomes `request-<date>-<n>.md` and is reset; when `inbox.requestJson` is on, answers and requests that another system wrote into `inbox/request.json` are taken over too). Entries of `requestJson.problems` stay in that file with an error: name them in the summary, do not guess.
3. `sdd-amber inbox status --json --exit-zero`: note `counts`, `questions` (with `answerState`) and `items` (path, source, kind, areas). Nothing in the inbox and nothing answered → report "inbox is empty", write last-run and stop.
4. With an `--answers` file: `sdd-amber inbox answer Q7 --select a,c Q8 --none Q9 --text "<t>" Q10 --skip Q11 --drop` (one call; flags as in the file entries). An exit code 1 names the invalid answers: report them, do not guess.

## Step 1 — apply (when `questionsAnswered` > 0 or ready features exist)
`sdd-amber phase step apply` (progress for other applications; never fails the skill).
For each area with answered questions (take the area from the question's `[area]`; free-standing notes with no open question are handled in step 2) start one resolver, then wait for its result before the next:
> Mode: apply. Area: `<area>`. Answered questions: <Q ids>. Settings: confirmFeatures=<bool>, requireReasons=<bool>, projectVersion=<value>. Apply the answers to the specs, rationale, decisions and audit events as your instructions say; write the list of fully settled inbox files.

Afterwards: `sdd-amber index`, `sdd-amber validate`; errors are shown and fixed by one more resolver (mode apply, task: "fix these validation errors: …") at most once. Then archive: `sdd-amber inbox archive --answered-questions` and `sdd-amber inbox archive <names>` for the file names in the `.amber/.state/work/resolved-apply-*.txt` lists the resolvers reported (read these tiny lists), after the **wish check** below. `skip` questions and unanswered questions stay.

## Step 2 — settle (when unprocessed inbox files exist)
`sdd-amber phase step ask` (progress for other applications; never fails the skill).
1. Group `items` by their first area (no area → `general`). **Fewer cold starts are faster:** when there are at most 12 inbox files in total, or at most 3 groups, start **one** resolver for all of them (name every area and file in the task); otherwise one resolver per group. Run them one at a time, with the remaining question budget (at most **25 new questions in the whole round**; stop starting resolvers when it is used up and count what remains):
> Mode: ask. Area: `<area>`. Inbox files: <names>. Question budget: <n>. Settings: confirmFeatures=<bool>, requireReasons=<bool>, projectVersion=<value>. Group and de-duplicate, decide every finding and open point yourself, derive atomic requirements, run the readiness check, apply the result. Findings from extract never become a question; a question that is still unavoidable elsewhere is written with `Q?`.
2. After the resolvers: `sdd-amber phase step archive`, `sdd-amber inbox number --json` (assigns the final IDs), then `sdd-amber index`, `sdd-amber validate` (fix once as in step 1) and archive the files of `.amber/.state/work/resolved-ask-*.txt`, after the **wish check** below.
3. **Architecture trigger.** A resolver result `Open points:` line starting `Architecture trigger:` (`T-id | topic | areas | rules`) means: invoke the `sdd-amber:architect` skill (Skill tool, arguments: the topic, plus the areas, rules and trigger in the same text). With `none` as T-id the resolver could not rank a structural choice: omit the trigger. The comparison runs without asking the user and records a decision. Afterwards start one more resolver in mode apply for that feature ("the architecture decision `<D-id>` exists; apply the feature"). If the comparison is blocked, say so in the summary: the feature stays in the inbox.
4. Extract plan: once no other file with source `extract` is left in the inbox, and `inbox/extract-plan.md` has no row with status `todo` or `failed` (look with Grep), archive it: `sdd-amber inbox archive extract-plan.md`. If chunks are still open, leave it: `/sdd-amber:extract` continues from it.

## Wish check (before every archive of files)
It makes sure that no line of a wish is lost. For each file name in the `resolved-*.txt` lists: `sdd-amber audit lines <name> --json --exit-zero`. `required` false → archive it, no check. Otherwise:
1. Lines with state `open`: one resolver in mode apply ("lines <numbers> of `<name>` have no requirement: add what is missing, or settle them with `audit lines --settle` and a reason"). Collect the open lines of all files into one resolver.
2. Start **one** `sdd-amber:amber-reviewer` for all these files (model alias `models.review` from preflight):
> Mode: wish check. Files: `<for each: inbox file; requirements (IDs from the field "requirements"); lines (numbers from "lines"); checkFile>`.
3. `audit lines` again. Lines `rejected` → one resolver in mode apply with their numbers and `problem` texts ("correct the rules with a new event, `--relates` the first one"), then step 2 once more **for these files only**. Never a third time.
4. Still rejected → one resolver (mode ask) writes **one** question per file into `questions.md` that names what is unclear; run `inbox number`. The file stays in the inbox.
5. Archive the files whose lines are all `ok`. `inbox archive` refuses the others; **never use `--accept-gaps`**, it is the user's decision. Name files that stay, with their line numbers, in the summary.

## Step 3 — finish
`sdd-amber phase step finish` (progress for other applications; never fails the skill).
1. `sdd-amber inbox status --json --exit-zero`. Summary in a few lines, no file contents: questions answered and applied, features applied (with their event IDs from the resolvers' counts), rules added, decisions created, **the choices that change the software** (from the resolvers' results) with the hint that a note in `requests.md` changes any of them, new questions if any, **how many items and questions remain** and what the user must do.
2. Next step as a concrete command or action: unanswered questions → "answer them in `.amber/inbox/questions.md` (edit the `Answer:` lines) and run `/sdd-amber:resolve` again"; ready planned rules → `/sdd-amber:implement`; empty inbox → "everything resolved".
3. `sdd-amber last-run --skill resolve --result <ok|partial|blocked> --summary "<summary>" --changed <specs, decisions, events> --questions <Q ids asked>`.

## Notes
- A note that is a clear instruction needs no question; the resolver applies it directly (with a decision record where a rule is removed or replaced).
- `Answer: skip` defers a question, `Answer: drop` discards its items without a blueprint change.
- A feature is clarified only here; `implement` never asks.
