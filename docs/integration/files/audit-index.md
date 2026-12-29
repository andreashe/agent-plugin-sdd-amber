# `.amber/audit/index.json`: is my wish built?

Use this file to answer what was asked for, what of it is built, and why. It is committed to git, so a ticket
system or a report can read it without running anything. Schema: `sdd-amber/audit-index`.

It is rebuilt when an event or a rule status changes. `sdd-amber audit status --json` computes it now.

## The idea

```text
feature (one wish, E00002 "Family discount")
  requirement (E00002.R1, one checkable expectation)
    rule (fees-7, in a spec.md, has a status)
```

Only rules have a stored status. The status of a requirement and of a feature is computed from the rules.

| Status | Requirement | Feature |
|---|---|---|
| `done` | all its rules are `implemented` or `shortcut` | all requirements are done |
| `done-with-shortcuts` | (not used) | done, with at least one `shortcut` |
| `covered` | all its rules existed before this request and are built: nothing new was needed | (not used) |
| `partial` | some rules are built | some are built |
| `planned` | none is | none is |
| `dropped` | all its rules are removed | the feature was dropped |

`planned` means **not yet verified**. Usually the code is missing. It can also exist without a tagged test or
without a review. A rule becomes `implemented` with `sdd-amber rules promote`.

Run the commands in the project root (the folder with `.amber/`). The outputs are real. They come from a copy of `examples/club-manager`. The commands need `jq`.

## Which wishes exist, and where do they stand?

```sh
jq -r '.features[] | "\(.event) \(.title): \(.status)"' .amber/audit/index.json
```

```text
E00002 Family discount: partial
```

`partial`: a part of the wish is built. Look at its requirements.

## Is my wish done? Which part is missing?

```sh
jq -r '.features[] | select(.event == "E00002") | .requirements[] | "\(.id) \(.status): \(.text)"' .amber/audit/index.json
```

```text
E00002.R1 planned: A family of at least three members receives a 20% reduction of its total yearly fee.
E00002.R2 done: Children are members of the family for this reduction.
E00002.R3 planned: The reduction is calculated after the half-year reduction of members who joined late in the year.
```

`done` and `covered` are fulfilled. `planned` and `partial` are still open.

## What is left to do, over all wishes?

```sh
jq -r '.features[].requirements[] | select(.status == "planned" or .status == "partial") | "\(.id) \(.rules | join(","))"' .amber/audit/index.json
```

```text
E00002.R1 fees-7
E00002.R3 fees-8
```

Start `/sdd-amber:implement`. If the code already exists, write a test tagged with the rule ID and run
`sdd-amber rules promote <id>`.

## A status report for people who do not read JSON

```python
import json

with open(".amber/audit/index.json", encoding="utf-8") as handle:
    index = json.load(handle)
for feature in index["features"]:
    requirements = feature["requirements"]
    built = sum(r["status"] in ("done", "covered") for r in requirements)
    print("%s: %d of %d requirements fulfilled" % (feature["title"], built, len(requirements)))
    print("Why:", feature["businessReason"]["text"])
```

```text
Family discount: 1 of 3 requirements fulfilled
Why: The club wants to keep large families as members; several families left because the total fee was too high.
```

## Why does this rule exist?

Someone finds rule `fees-7` and asks who wanted it.

```sh
jq -r '.features[] | .title as $title | .rules[] | select(.id == "fees-7") | "\($title) (\(.requirements | join(", "))): \(.rationale)"' .amber/audit/index.json
```

```text
Family discount (E00002.R1): The club wants to keep large families as members; families had left because the total cost was too high.
```

## Which rules have no recorded wish?

```sh
jq -r '"baseline rules: \([.baselines[].rules] | add), without origin: \(.rulesWithoutOrigin | join(", "))"' .amber/audit/index.json
```

```text
baseline rules: 38, without origin: events-5
```

Rules taken over from existing code are under `baselines`. Rules that no event mentions are under
`rulesWithoutOrigin`; `sdd-amber validate` warns about them. Both are not listed as requirements.

## Built is not the same as proven

`done` says the rules are marked built. It does not say the tests pass now. For that proof, for example before a
release, use `sdd-amber audit coverage --run-tests`, see [requirement-coverage.md](../requirement-coverage.md).

## All fields

| Field | Example | Meaning |
|---|---|---|
| `features[].event` | `E00002` | ID of the wish |
| `features[].title`, `date`, `summary` | `Family discount` | neutral wording, not the words of the user |
| `features[].source` | `prompt` | where the wish came from |
| `features[].sources[].path` | `.amber/inbox/archive/...` | the inbox notes; a ticket system finds "its" wish here (see [recipes.md](../recipes.md), recipe 2) |
| `features[].businessReason` | `text`, `basis` | why; `basis` is `stated`, `derived` or `not stated` |
| `features[].requirements[].id`, `text`, `status` | `E00002.R1` | one expectation and whether it is built |
| `features[].requirements[].rules` | `["fees-7"]` | the rules that fulfil it |
| `features[].requirements[].from` | `null` | source and lines; `null` for a prompt |
| `features[].rules[]` | `fees-7`, `planned` | status, `since`, `verify` (`test` or `review`), spec file, reason |
| `features[].counts` | `"planned": 2` | rules by status; `reviewOnly` counts review rules |
| `features[].decisions` | `["D00006"]` | choices made for this wish |
| `features[].releasedIn` | `null` | version that released it |
| `architecture[]` | | why the architecture is as it is: `decision`, `winner`, `variants[]` (`score`, `excluded`), `passesAgreed` |
| `summary` | `"done": 0` | totals |

## Example file

The rule list of the feature is cut to its first rule. The example has no architecture decision yet.

```json
{
  "schema": "sdd-amber/audit-index",
  "schemaVersion": 1,
  "blueprintRoot": ".",
  "features": [
    {
      "event": "E00002",
      "title": "Family discount",
      "date": "2026-12-21",
      "source": "prompt",
      "path": ".amber/audit/E00002-feature-family-discount.md",
      "summary": "A discount for large families on the yearly fee, where children count towards the family size.",
      "businessReason": {
        "text": "The club wants to keep large families as members; several families left because the total fee was too high.",
        "basis": "stated"
      },
      "sources": [],
      "status": "partial",
      "changes": [],
      "requirements": [
        {
          "id": "E00002.R1",
          "text": "A family of at least three members receives a 20% reduction of its total yearly fee.",
          "reason": null,
          "from": null,
          "rules": ["fees-7"],
          "status": "planned",
          "anchor": "E00002.R1"
        },
        {
          "id": "E00002.R2",
          "text": "Children are members of the family for this reduction.",
          "reason": "Families with children are the group that left because of cost.",
          "from": null,
          "rules": ["members-4"],
          "status": "done",
          "anchor": "E00002.R2"
        }
      ],
      "rules": [
        {
          "id": "fees-7",
          "status": "planned",
          "since": "—",
          "verify": "test",
          "spec": ".amber/behavior/fees/spec.md",
          "anchor": "fees-7",
          "requirements": ["E00002.R1"],
          "rationale": "The club wants to keep large families as members; families had left because the total cost was too high."
        }
      ],
      "counts": { "implemented": 1, "shortcut": 0, "planned": 2, "removed": 0, "reviewOnly": 0 },
      "decisions": ["D00006"],
      "releasedIn": null
    }
  ],
  "architecture": [],
  "baselines": [
    { "event": "E00001", "rules": 38, "path": ".amber/audit/E00001-baseline-from-extract.md" }
  ],
  "rebuilds": [],
  "rulesWithoutOrigin": ["events-5"],
  "summary": { "features": 1, "done": 0, "partial": 1, "planned": 0, "dropped": 0, "architectureDecisions": 0 }
}
```
