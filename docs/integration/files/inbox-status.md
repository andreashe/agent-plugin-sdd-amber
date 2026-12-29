# `.amber/inbox/status.json`: who waits for an answer?

Use this file to show the open questions in a chat, a ticket or an editor, and to send the answers back.
`questions.md` stays the source of truth. The file is not committed. Schema: `sdd-amber/inbox-status`.

It is written by CLI commands that change the inbox and by hooks. A note that a person drops into the folder shows
up at the next write. `sdd-amber inbox status --json` computes it now.

Run the commands in the project root (the folder with `.amber/`). The outputs are real. They come from a copy of `examples/club-manager`. The commands need `jq`.

## Is it my turn or the plugin's turn?

```sh
jq -r '.state' .amber/inbox/status.json
```

```text
needs-user
```

| `state` | Meaning | What to do |
|---|---|---|
| `needs-user` | a question is unanswered or invalid | answer it |
| `needs-resolve` | answers, notes or `requests.md` wait | run `/sdd-amber:resolve` |
| `idle` | only skipped questions are left | nothing |
| `empty` | nothing is there | nothing |

The first that applies wins.

## Send the open questions to a person

```sh
jq -r '.questions[] | select(.answerState == "unanswered") | "\(.id) [\(.area)] \(.title)"' .amber/inbox/status.json
```

```text
Q1 [events] Should a member be told when they move up from the waiting list?
Q3 [members] Which address parts should be stored separately?
```

## Show the choices of a question

```sh
jq -r '.questions[] | select(.id == "Q1") | "\(.context)\n" + ([.options[] | "\(.key)) \(.label)"] | join("\n")) + "\nsuggested: \(.suggested | join(","))"' .amber/inbox/status.json
```

```text
events-5 moves the first waiting member up when a participant cancels (D00008). The decision does not say whether the member is informed.
a) no notice, the board tells the member by hand
b) a line is printed by the cancel command
c) a mail is sent
suggested: b
```

`select` tells how to ask: `one` (one choice), `many` (several), `text` (free text, `options` is empty).

## Send the answer back

```sh
jq -r '.questions[] | select(.id == "Q1") | .answerCommand | join(" ")' .amber/inbox/status.json
```

```text
sdd-amber inbox answer Q1 --select <keys>
```

Replace `<keys>` or `<text>` and run it. `answerCommand` is an argument list: run it as a list, never as a shell
string. See [recipes.md](../recipes.md).

## Did my wish arrive, and was it handled?

```sh
jq -r '.items[] | "\(.source) \(.date) processed=\(.processed) \(.areas | join(","))"' .amber/inbox/status.json
```

```text
human 2026-12-21 processed=false fees
```

`source` is who wrote it: for example `human`, `extract`, `resolve` or `external`. A note added with
`inbox add --source <name>` of your own system shows `external` here; your name is in the file name (`path`). A handled note moves to `inbox/archive/`; find the feature it became in
[audit-index.md](audit-index.md).

## All fields

| Field | Example | Meaning |
|---|---|---|
| `counts.questionsUnanswered` | `2` | also `Answered`, `Invalid`, `Skipped` |
| `counts.itemsUnprocessed` | `1` | notes not yet handled |
| `counts.requestsPending` | `false` | `requests.md` has new wishes |
| `questions[].context`, `evidence` | | why it is asked and where to look |
| `questions[].suggested` | `["b"]` | the choice the plugin proposes |
| `questions[].answer` | `null` | or `{"keys": [...]}`, `{"text": "..."}`, `{"other": "..."}`, `"skip"`, `"drop"` |
| `questions[].answerState` | `unanswered` | or `answered`, `invalid`, `skipped`, `dropped` |
| `questions[].source` | `path`, `line` | place in `questions.md` |
| `items[].kind` | `note` | `note`, `feature`, `finding`, `question`, `report` |

## Example file

Trimmed to the first of three questions. `Q2` allows several choices, `Q3` wants free text.

```json
{
  "schema": "sdd-amber/inbox-status",
  "schemaVersion": 1,
  "generatedAt": "2026-12-21T20:23:43+01:00",
  "blueprintRoot": "/home/me/work/club-manager",
  "state": "needs-user",
  "counts": {
    "questionsUnanswered": 2,
    "questionsAnswered": 1,
    "questionsInvalid": 0,
    "questionsSkipped": 0,
    "itemsUnprocessed": 1,
    "requestsPending": false
  },
  "nextAction": {
    "who": "user",
    "what": "answer-questions",
    "command": "/sdd-amber:resolve",
    "hint": "Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve."
  },
  "questions": [
    {
      "id": "Q1",
      "area": "events",
      "title": "Should a member be told when they move up from the waiting list?",
      "select": "one",
      "options": [
        { "key": "a", "label": "no notice, the board tells the member by hand" },
        { "key": "b", "label": "a line is printed by the cancel command" },
        { "key": "c", "label": "a mail is sent" }
      ],
      "suggested": ["b"],
      "answer": null,
      "answerState": "unanswered",
      "context": "events-5 moves the first waiting member up when a participant cancels (D00008). The decision does not say whether the member is informed.",
      "evidence": [
        { "path": ".amber/behavior/events/decisions/D00008-waiting-list-moves-up-automatically.md" }
      ],
      "source": { "path": ".amber/inbox/questions.md", "line": 8, "anchor": "Q1" },
      "answerCommand": ["sdd-amber", "inbox", "answer", "Q1", "--select", "<keys>"]
    }
  ],
  "items": [
    {
      "path": ".amber/inbox/request-2026-12-21-1.md",
      "source": "human",
      "kind": "note",
      "areas": ["fees"],
      "date": "2026-12-21",
      "processed": false
    }
  ]
}
```
