# `.amber/.state/log.jsonl`: what changed since I last looked?

Use this file when your system must react to changes, for example to copy new data to a dashboard. It saves you
from reading all files again. One JSON object per line. Not committed. It is not an audit: the record of decisions
is `.amber/audit/`.

Run the commands in the project root (the folder with `.amber/`). The outputs are real. They come from a copy of `examples/club-manager`. The commands need `jq`. Before the examples, a wish was added with `inbox add --source ticketsystem` and
`Q1` was answered with `inbox answer`.

## Is there anything new?

Remember how many lines you read. Read only what comes after. `seen` is your stored number.

```python
seen = 0
with open(".amber/.state/log.jsonl", encoding="utf-8") as handle:
    lines = handle.readlines()
if len(lines) < seen:
    seen = 0  # the file was rotated
print("new changes" if lines[seen:] else "nothing new")
```

```text
new changes
```

The log is rotated at 5 MB, so a file that became smaller starts again. See
[dashboard-mirror.py](../../../examples/integration/dashboard-mirror.py) for a full reader.

## Did somebody add or answer something in the inbox?

```sh
jq -r 'select(.command | startswith("inbox ")) | "\(.command): \(.changed | join(", ") | sub("-[0-9]{4}-[0-9]{2}-[0-9]{2}-"; "-<date>-"))"' .amber/.state/log.jsonl
```

```text
inbox add: file:.amber/inbox/ticketsystem-<date>-1.md
inbox answer: file:.amber/inbox/questions.md
```

## Did something fail?

```sh
jq -r 'select(.result != "ok") | "\(.at) \(.command): \(.result)"' .amber/.state/log.jsonl
```

```text

```

No output means every logged command was ok.

## All fields

| Field | Example | Meaning |
|---|---|---|
| `at` | `2026-12-21T20:24:08+01:00` | when |
| `command` | `inbox answer` | which command |
| `skill` | `null` | the calling skill (`--skill <name>`), else `null` |
| `changed` | `["file:.amber/inbox/questions.md"]` | what changed ([references.md](../references.md)) |
| `result` | `ok` | outcome |

## Example lines

```json
{"at": "2026-12-21T20:23:34+01:00", "command": "trust", "skill": null, "changed": ["file:.amber/.state/trust.json"], "result": "ok"}
{"at": "2026-12-21T20:23:59+01:00", "command": "inbox add", "skill": null, "changed": ["file:.amber/inbox/ticketsystem-2026-12-21-1.md"], "result": "ok"}
{"at": "2026-12-21T20:24:08+01:00", "command": "inbox answer", "skill": null, "changed": ["file:.amber/inbox/questions.md"], "result": "ok"}
```
