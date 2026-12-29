# Questions and answers through `request.json`

The plugin sometimes needs a decision from a person. This page shows how a front end displays these questions and sends the answers back to an agent in AgentCore. Every field of the file is explained in [files/request.md](../files/request.md).

## Switch it on

In `.amber/amber.json`:

```json
{ "inbox": { "requestJson": true } }
```

From then on `.amber/inbox/request.json` always holds the open questions.

## The way of an answer

```mermaid
sequenceDiagram
  participant P as Person
  participant F as Front end
  participant A as AgentCore agent
  participant I as .amber/inbox
  A->>I: resolve writes questions
  I-->>F: request.json (notification or action "request")
  F->>P: shows a selection or a text field
  P->>F: answers
  F->>A: action "respond"
  A->>I: 1. writes the answers into request.json
  A->>I: 2. inbox take-requests checks and takes them over
  A-->>F: what was taken, what was wrong
  F->>A: action "resolve"
  A->>I: works with the answers
```

**Why do the questions stay in the file with the answers?** One file is then enough. The front end does not have to join two files, an answer cannot belong to a question that is gone, and a wrong answer gets its error text next to the question. `questions.md` remains the source for the plugin.

## 1. Get the questions

Either the plugin sends them (`"send": ["request"]`, see [notifications.md](notifications.md)), or the front end asks:

```sh
python examples/agentcore/client.py --arn <arn> --session <id> request
```

One question looks like this:

```json
{
  "id": "Q1",
  "area": "members",
  "type": "single-choice",
  "title": "Should a member be told when they move up from the waiting list?",
  "context": "Today nobody is told.",
  "options": [
    { "key": "a", "label": "Yes, by e-mail", "suggested": true },
    { "key": "b", "label": "No", "suggested": false }
  ],
  "accepts": ["keys", "other", "skip", "drop"],
  "answer": null,
  "answerState": "unanswered",
  "error": null
}
```

## 2. Show them

`type` says which control to draw. `accepts` says what else the person may do.

| `type` | Show | Send back |
|---|---|---|
| `single-choice` | radio buttons | `{"keys": ["a"]}` |
| `multiple-choice` | check boxes | `{"keys": ["a", "c"]}`, or `{"none": true}` for "none of these" |
| `text` | a text field; the person **must** write the answer | `{"text": "Blue Club"}` |

| `accepts` contains | Offer | Send back |
|---|---|---|
| `other` | a field "something else" next to the options | `{"other": "Yes, but by letter"}` |
| `skip` | "later": the question stays open | `{"skip": true}` |
| `drop` | "not relevant": the topic is closed without a change | `{"drop": true}` |

Preselect the options with `suggested: true`. Show only questions whose `answerState` is `unanswered`, `invalid` or `skipped`.

## 3. Send the answers

The request to the runtime. `requests` is optional: new wishes the person has:

```json
{
  "schema": "sdd-amber/agentcore-request",
  "schemaVersion": 1,
  "action": "respond",
  "args": {
    "answers": { "Q1": { "keys": ["a"] }, "Q3": { "text": "street, number, postal code, city" } },
    "requests": [ { "text": "Members want to pause their membership.", "areas": ["members"] } ]
  }
}
```

The same from the command line:

```sh
python examples/agentcore/client.py --arn <arn> --session <id> respond '{"Q1": {"keys": ["a"]}}'
```

In the container, `do_respond` in [actions.py](../../../examples/agentcore/actions.py) does two steps:

1. `exchange.fill` writes the answers into `request.json` ([exchange.py](../../../examples/agentcore/exchange.py), about 50 lines to copy).
2. `sdd-amber inbox take-requests --json` checks every answer, moves the valid ones to `questions.md` and turns each wish into a note.

The result:

```json
{
  "answered": ["Q1"],
  "notes": [".amber/inbox/human-2026-12-29-1.md"],
  "problems": [ { "ref": "question:Q3", "message": "Q3: the text answer must be one non-empty line" } ],
  "request": { "schema": "sdd-amber/request" }
}
```

- `answered` and `notes` are done.
- `problems` need the person again. The same text is in `error` of the question in `request`, so you can show the form once more. The other answers are not affected.

## 4. Continue

```sh
python examples/agentcore/client.py --arn <arn> --session <id> resolve
```

`resolve` turns the answers into rules. New questions may appear; then the circle starts again. When `status.nextAction.what` is `run-implement`, everything is clear and the build can start.

`resolve` also takes the file over by itself at its start, together with `requests.md`. A front end that can write into the project folder (strategy `volume`) may therefore fill `request.json` directly and start `resolve`. Write to a temporary file and rename it, so that nobody reads half a file.

## Which way to use

| Situation | Use |
|---|---|
| a front end shows forms and wants errors per question | `request` and `respond` (this page) |
| a script answers by command | `questions` and `answer`, or `sdd-amber inbox answer` |
| answers are known before a skill starts | `answers` of the request ([README.md](README.md)) |
