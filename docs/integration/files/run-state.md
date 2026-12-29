# Run state files: why did a run stop?

`.amber/rebuild-state.json` (a rebuild) and `.amber/.state/implement-state.json` (an `implement` run) are what the
run engine works from. **Read [progress.md](progress.md) first.** Open a state file only to debug a stopped run,
for example to see blocked items and assumptions in full. Schemas: `sdd-amber/rebuild-state`,
`sdd-amber/implement-state`. Not committed.

Do not write these files. Use `implement pause|resume|abort` and `rebuild pause|resume` ([cli.md](../cli.md)).

The examples run in the new project of a rebuild that was paused. The commands need `jq`.

## Why did the run stop, and where?

```sh
jq -r '"\(.kind) \(.state) at step \(.step): \(.reason), \(.progress.done)/\(.progress.total) rules"' .amber/rebuild-state.json
```

```text
rebuild paused at step 0 setup: paused by the user, 0/41 rules
```

## Is something blocked or assumed?

```sh
jq -r '"blocked: \(.blocked | length), assumptions: \(.assumptions | length)"' .amber/rebuild-state.json
```

```text
blocked: 0, assumptions: 0
```

`blocked[]` has `ref` and `reason`. `assumptions[]` lists points that the agents decided on their own: read them
after the run and correct what is wrong with a new wish.

## All fields

| Field | Example | Meaning |
|---|---|---|
| `kind` | `rebuild` | which engine |
| `state`, `reason` | `paused`, `paused by the user` | as in [progress.md](progress.md) |
| `step`, `area`, `attempt` | `0 setup`, `null`, `1` | where it stands |
| `startedAt`, `updatedAt` | | times |
| `scope` | `area:data` | what is built |
| `progress` | `done`, `total`, per area | rules built |

Other keys (`runId`, `steps`, `rules`, …) belong to the engine and may change within a version.

## Example

The head of a rebuild's state after `rebuild next` and `rebuild pause`:

```text
rebuild paused at step 0 setup: paused by the user, 0/41 rules
```
