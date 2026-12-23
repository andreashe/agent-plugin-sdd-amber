# Workflow: existing project

Use this when code already exists and was written without sdd-amber. The goal is a blueprint that records what the software should do, without inheriting its accidents.

## Overview

```mermaid
flowchart TD
  A["init"] --> B["presets"] --> C["extract"]
  C --> D["one agent per chunk<br/>writes findings into the inbox"]
  D -- "chunk failed: run it again" --> C
  D --> E["resolve"]
  E --> Q{"questions?"}
  Q -- "yes: answer questions.md" --> E
  Q -- no --> F["rules, decisions and<br/>a baseline event are written"]
  F --> G["add missing tests"] --> H["daily development"]
  classDef user fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef auto fill:#dcfce7,stroke:#15803d,color:#111827
  classDef stop fill:#fee2e2,stroke:#b91c1c,color:#111827
  class A,B,C,E,G,H user
  class D,F auto
```

Blue: you do or type it. Green: runs by itself.

## Step 1: init and presets

```
/sdd-amber:init
/sdd-amber:presets docs-split
```

`init` looks at your project files (it does not run anything), stores the detected test command and creates the standard files. It asks nothing; areas appear when `resolve` or `extract` need them. See [workflow-new-project.md](workflow-new-project.md) for the details of both steps.

## Step 2: extract

```
/sdd-amber:extract              # code only
/sdd-amber:extract --history    # code and your past Claude Code sessions
```

Before it starts, `extract` shows:

- the number of chunks and the estimated input tokens, and the model (`models.extract`, default `haiku`). It only informs; extraction starts without asking.
- your session history, only when you typed `--history`. Claude Code keeps your past conversations under `~/.claude/projects/`. Your own past instructions are the most reliable source of fixed requirements ("the export must use format XYZ"). The skill extracts only your messages, masks values that look like credentials, and writes them to `.amber/.state/history/` (never committed). Without `--history` this source is skipped.
- a warning: Claude Code deletes old sessions after `cleanupPeriodDays` (30 by default). Raise it in `~/.claude/settings.json` (for example to `365`) before you extract, if you want older history. See [configuration.md](configuration.md#cleanupperioddays).

Both sources in detail, with privacy, cost and what to do when no sessions are found: [extract-from-code-and-history.md](extract-from-code-and-history.md).

Then it:

1. inventories the repository (`git ls-files` when it is a git repository; otherwise a directory walk) and writes `inbox/extract-plan.md`, a table of chunks.
2. proposes the areas and creates missing ones.
3. starts one extractor agent per chunk, at most four at the same time. Each agent writes `inbox/extract-<chunk>.md`. You only see short results.

Every finding is classified as:

| Class | Meaning |
|---|---|
| intended | There is evidence: your instruction, a comment, a test, documentation. |
| unclear | Plausible, but no evidence. |
| suspicious | Looks accidental, a workaround or a bug. |

Nothing is written into a spec yet.

You can run `extract fees` for one area. A later run processes only new or changed chunks, and it also continues an interrupted run.

## Step 3: resolve

```
/sdd-amber:resolve
```

`resolve` groups the findings per area, merges duplicates and writes questions into `.amber/inbox/questions.md`. A question looks like this (from the example):

```
## Q1 [events] Should a member be told when they move up from the waiting list?
- Select: one
- Context: events-5 moves the first waiting member up when a participant cancels (D00008). The decision does not say whether the member is informed.
- Options:
  - a: no notice, the board tells the member by hand
  - b: a line is printed by the cancel command
  - c: a mail is sent
- Suggested: b
- Answer:
```

Answer by editing the `Answer:` line (`b`; several keys for `Select: many`; free text for `Select: text`). Other answers: `skip` defers the question, `drop` discards its items.

Run `/sdd-amber:resolve` again. It writes the confirmed rules into the specs. Rules that describe existing behavior get the status `implemented`. They show up in `status` as "no test" until a tagged test exists. Decisions are recorded, and one `baseline` event lists everything accepted in the round.

Repeat until `sdd-amber inbox status` says the inbox is empty or `status` says nothing is left to do.

## Step 4: close the gaps

`status` lists rules without a tagged test. Ask Claude to write the tests, tagged with the rule IDs. Suspicious findings you accepted as deliberate become `shortcut` rules with a decision. Findings you rejected disappear.

## Step 5: develop

Continue with [workflow-daily-development.md](workflow-daily-development.md).

## Cost and time

Chunk size is `extract.chunkTokens` (default 50,000 tokens). A repository of 500,000 tokens makes about ten chunks. Use a cheap model for extraction. Use `resolve` with a mid-tier model. See [configuration.md](configuration.md#models-and-cost).

## Common problems

- Extract finds too much: see [troubleshooting.md](troubleshooting.md#extract-finds-too-much).
- You get hundreds of questions: `resolve` asks at most 25 new questions per round. Answer them and run it again.
