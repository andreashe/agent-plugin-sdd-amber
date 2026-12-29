# `.amber/inbox/request.json`: let a front end ask and answer

Use this file when a person should answer in your own user interface. It holds the questions, takes the answers and takes new wishes. Schema: `sdd-amber/request`. It is not committed.

The file exists only when it is switched on in `.amber/amber.json`:

```json
{ "inbox": { "requestJson": true } }
```

It is rewritten together with [inbox/status.json](inbox-status.md). `questions.md` stays the source.

| | `inbox/status.json` | `inbox/request.json` |
|---|---|---|
| Who writes | only the plugin | the plugin **and** your system |
| Purpose | see what the inbox waits for | show forms, send answers and wishes |
| Answer through | `sdd-amber inbox answer` | the field `answer` in the file |

## Show a question

```json
{
  "schema": "sdd-amber/request",
  "schemaVersion": 1,
  "generatedAt": "2026-12-29T10:15:00+01:00",
  "questions": [
    {
      "id": "Q7",
      "area": "fees",
      "type": "multiple-choice",
      "title": "Which months are free?",
      "context": "The old software had two free months.",
      "options": [
        { "key": "a", "label": "July", "suggested": true },
        { "key": "b", "label": "August", "suggested": true },
        { "key": "c", "label": "December", "suggested": false }
      ],
      "accepts": ["keys", "none", "other", "skip", "drop"],
      "answer": null,
      "answerState": "unanswered",
      "error": null
    }
  ],
  "requests": []
}
```

| Field | Meaning | Use it to |
|---|---|---|
| `id` | never used twice | match the answer to the question |
| `area` | the part of the software | group the questions |
| `type` | `single-choice`, `multiple-choice` or `text` | choose radio buttons, check boxes or a text field. **`text` means that the person must write the answer** |
| `title`, `context` | the question and its background (`null` when there is none) | show both; the context often decides |
| `options` | key, label, and whether the plugin suggests it; empty for `text` | draw the choices and preselect the suggestion |
| `accepts` | the answer forms this question allows | show extra controls such as "something else" or "later" |
| `answer` | the answer, or `null` | fill it in; show it again later |
| `answerState` | see below | decide what to show |
| `error` | why an answer was refused | show it next to the field |

## Answer a question

Put an object with exactly one key into `answer`:

| Form | Example | Allowed for |
|---|---|---|
| `keys` | `{"keys": ["a", "b"]}` | choices; `single-choice` takes one key |
| `none` | `{"none": true}` | `multiple-choice`: none of the options |
| `other` | `{"other": "Only July, from 2027 on"}` | choices: an own answer in one line |
| `text` | `{"text": "Blue Club"}` | `text`: one line |
| `skip` | `{"skip": true}` | all: decide later |
| `drop` | `{"drop": true}` | all: the topic is not relevant |

Then let the plugin take the answers over. `/sdd-amber:resolve` does it at its start. To check them at once:

```sh
sdd-amber inbox take-requests --json
```

`requestJson` in the output lists `answered`, `notes` and `problems`.

| `answerState` | Meaning | Show |
|---|---|---|
| `unanswered` | nobody answered | the form |
| `submitted` | an answer is in the file but was not taken over yet | "waiting" |
| `answered`, `dropped` | taken over; the next `resolve` uses it. A later change in the file has no effect; use `sdd-amber inbox answer` | the answer, read-only |
| `invalid` | refused, see `error` | the form with the error |
| `skipped` | postponed | the form, in a list "later" |

After `resolve` used an answer, the question disappears from the file.

## Send a new wish

Add an object to `requests`. `areas` is optional. It has the same effect as writing into `requests.md`:

```json
{ "requests": [ { "text": "Members want to pause their membership.", "areas": ["members"] } ] }
```

The take-over turns it into a note and removes it from the file. A wish with an unknown area stays, with an `error`.

## Write safely

- Read the file, change only `answer` and `requests`, and write it back at once. Do not keep an old copy for minutes.
- Write a temporary file and rename it. The plugin never overwrites a file that is not valid JSON; it reports it.
- What you wrote survives until it is taken over, also when the plugin rewrites the file in between.

[exchange.py](../../../examples/agentcore/exchange.py) shows this in about 50 lines. The whole way from a front end to a hosted agent is in [questions-and-answers.md](../agentcore/questions-and-answers.md).
