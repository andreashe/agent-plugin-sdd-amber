# Extracting rules from code and Claude history

`/sdd-amber:extract` recovers what a project should do when nobody has written it down. It has two sources:

| Source | What it is good for | How to use it |
|---|---|---|
| The repository: code, comments, tests, configuration, documentation | what the software does today | always read |
| Your past Claude Code sessions in this project | what you asked for, and why | only with `--history` |

The result is a list of findings in the inbox. `/sdd-amber:resolve` turns them into rules without asking you. This page explains both sources. The whole adoption of a project is in [workflow-existing-project.md](workflow-existing-project.md).

## In short

```
/sdd-amber:init
/sdd-amber:extract --history
/sdd-amber:resolve            # writes the rules
/sdd-amber:status             # shows rules without a test and what is left
```

## Before you start

1. **Keep old sessions.** Claude Code deletes sessions after `cleanupPeriodDays`, 30 days by default. Raise the value in `~/.claude/settings.json` before you need older ones; deleted sessions cannot be recovered:

   ```json
   { "cleanupPeriodDays": 365 }
   ```
2. **Exclude what is not yours.** Lock files, `node_modules`, `vendor`, `dist`, `build`, `target`, `.venv`, binaries and files over 1 MB are skipped anyway. Add generated folders in `.amber/amber.json`:

   ```json
   { "extract": { "exclude": ["generated/**", "legacy/**"] } }
   ```
3. **Think about cost.** The skill shows the number of chunks, the estimated tokens and the model, then starts at once. A repository of 500,000 tokens makes about ten chunks. To try it first, extract one area: `/sdd-amber:extract fees`.

## Extracting from code

```
/sdd-amber:extract
```

1. **Inventory.** The repository is cut into chunks of related files. The plan is `.amber/inbox/extract-plan.md`.
2. **Areas.** Missing areas are created from the topics found, for example `members` and `fees`.
3. **Reading.** One agent per chunk reads its files, up to four at a time (`extract.parallel`). The code never enters your conversation.
4. **Findings.** Each agent writes one file, `.amber/inbox/extract-<chunk>.md`.

A finding looks like this:

```markdown
### F-fees-01-004: Half fee when joining from July
- Area: fees
- Type: rule
- Class: intended
- Evidence: club/fees.py:41 ("half fee from July, monthly was too complicated")
- Proposed text: A member who joins in July or later pays half the yearly fee.
- Reason: Monthly billing was too complicated.
```

The class decides what happens next:

| Class | Meaning | What `resolve` does |
|---|---|---|
| `intended` | There is evidence: a comment, a test, documentation or your own instruction. | takes it over as a rule |
| `unclear` | Plausible, but no evidence. | takes over what the software does today; a detail without meaning for you is left out |
| `suspicious` | Looks like an accident, a workaround or a bug. | keeps today's behavior, or writes the correct behavior as a planned rule when it is an evident defect |

The spec need not be perfect. What neither code nor history explains is taken as it is, and you change single points later.

**Better code gives better findings.** Before a large extraction it pays to add a comment where you know the reason for something odd. One line with "because" gives the rule its reason.

## Extracting from Claude history

```
/sdd-amber:extract --history
```

Your own messages are the most reliable source. "The export must have exactly these three columns" is a fixed requirement, and no code can tell you that it was one.

What happens:

1. Claude Code keeps sessions under `~/.claude/projects/`. The skill looks up the sessions **of this project folder**. That folder lies outside the project, so it is read only when you type `--history`.
2. Only messages **you typed** are taken. Claude's answers, tool output, subagents and injected texts are skipped.
3. Values that look like passwords, tokens or keys are replaced by `[MASKED]`. Messages longer than 4,000 characters are cut.
4. The result goes to `.amber/.state/history/` in chunks. This folder is local and never committed.
5. Agents read these chunks like code. Their findings go to the inbox as `extract-history-<n>.md`, with the date of the session as evidence.

Afterwards you can delete `.amber/.state/history/`; the findings are in the inbox.

**Privacy.** The messages are read by the model you use in Claude Code, like everything in a session. They are not sent anywhere else. The masking recognizes common patterns, not every secret. If you typed something confidential in an unusual form, look through `.amber/.state/history/` or leave `--history` out.

**Look at the messages without a model.** This command writes the chunks to `.amber/.state/history/` and prints counts:

```
sdd-amber history-extract
```

**No sessions are found?**

| Cause | What to do |
|---|---|
| They were deleted after `cleanupPeriodDays`. | Nothing can bring them back. Raise the value for the future. |
| The project folder was moved or renamed. Sessions belong to the folder they ran in. | `sdd-amber history-extract --transcript <path of a .jsonl file>` reads one named file into `.amber/.state/history/`. Then ask Claude to write the rules it finds there into the inbox. |
| You worked on another computer. | Run the extraction there, commit the inbox, continue here. |
| The format is unknown (exit code 3), for example after a Claude Code update. | The skill says so and continues with the code only. |

## Code and history disagree

It happens: in March you asked for monthly fees, today the code calculates yearly ones. Both findings reach the inbox. `resolve` groups them and your own instruction wins, the latest one if there are several. The rule is then written as planned, and `/sdd-amber:implement` corrects the code.

## What resolve decides, and how you change it

```
/sdd-amber:resolve
```

`resolve` asks nothing about extracted findings. It writes the rules, records its choices in a decision with origin `ai` ("Choices made while taking over the existing software") and names in its summary the choices that change the software.

You disagree with one? Write it into `.amber/inbox/requests.md` in your own words, for example "the C key clears only the current entry", and run `/sdd-amber:resolve` again. Do this before `/sdd-amber:implement` if the choice changes the software.

Rules that describe today's behavior get the status `implemented`. `status` lists them as "no test" until a test with their ID exists. Ask Claude for these tests; they are what protects the behavior later, above all in a [rebuild](workflow-rebuild.md).

## Later runs

- **New code without a blueprint**, for example after a merge: run `/sdd-amber:extract` again. Only new and changed chunks are read.
- **Interrupted or failed chunks:** the same command continues.
- **Only the history:** there is no such mode. When all code chunks are done and unchanged, `/sdd-amber:extract --history` reads only the history.

## See also

- [workflow-existing-project.md](workflow-existing-project.md)
- [troubleshooting.md](troubleshooting.md#extract-finds-too-much)
- [faq.md](faq.md#are-my-session-transcripts-sent-anywhere)
