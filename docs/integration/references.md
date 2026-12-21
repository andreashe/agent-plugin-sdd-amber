# References

Everything in sdd-amber that has an identity can be named by one **reference string**. All JSON documents and all CLI input that names an entry use the same strings, so a value read from one document can be given to another command unchanged. (In the Markdown files the plain IDs are used — `fees-7`, `D00003` — because every ID pattern is unambiguous.)

## Reference kinds

| Kind | Reference | ID pattern | Unique within | Example from the club project |
|---|---|---|---|---|
| area | `area:<id>` | `[a-z][a-z0-9]*(-[a-z0-9]+)*` | blueprint | `area:fees` |
| layer | `layer:<id>` | same | blueprint | `layer:tech` |
| rule / fixed requirement | `rule:<id>` | `<area-or-layer>-F?<n>` | blueprint | `rule:fees-7`, `rule:fees-F1` |
| rationale entry | `rationale:<rule id>` (the entry covering that rule) | — | blueprint | `rationale:fees-7` |
| decision | `decision:D<nnnnn>` | `D\d{5,}` | blueprint | `decision:D00003` |
| audit event | `event:E<nnnnn>` | `E\d{5,}` | blueprint | `event:E00002` |
| requirement | `req:E<nnnnn>.R<n>` | `E\d{5,}\.R\d+` | blueprint | `req:E00002.R1` |
| question | `question:Q<n>` | `Q\d+` | blueprint lifetime | `question:Q1` |
| architecture comparison | `comparison:A<nnnnn>` | `A\d{5,}` | blueprint | `comparison:A00001` |
| finding | `finding:<file>#<id>` | `F-[a-z0-9-]+-\d+` | its inbox file | `finding:extract-fees-02.md#F-fees-02-014` |
| golden case | `golden:<area>/<case>` | `<area>/<case>` | blueprint | `golden:fees/bank-export-basic` |
| file | `file:<path>` optionally `#<anchor>` or `:<line>` | path relative to the blueprint root, forward slashes | — | `file:.amber/amber.json:3` |

## Reference objects

Wherever a JSON document points at something, it uses a **reference object**:

```json
{ "ref": "rule:fees-7", "path": ".amber/behavior/fees/spec.md", "line": 17, "anchor": "fees-7" }
```

`ref` is always present; `path`, `line` and `anchor` are added where known. Shorthand fields that hold only a reference string (`"details": "file:.amber/audit/index.json"`, `"scope": [ { "ref": "area:fees" } ]`) use the same strings.

**`ref` is stable, `line` is not.** A line number changes as soon as somebody edits the file; the reference of a rule, decision or event never does. Store `ref`, and resolve it with `get` when you need the place. Use `line` only to open an editor at the right spot right now.

## Resolving a reference: `sdd-amber get <ref> --json`

`get` resolves any reference to its location and its parsed data:

```json
{
  "schema": "sdd-amber/get",
  "schemaVersion": 1,
  "ref": "rule:fees-7",
  "path": ".amber/behavior/fees/spec.md",
  "line": 17,
  "anchor": "fees-7",
  "kind": "rule",
  "data": {
    "id": "fees-7",
    "fixed": false,
    "area": "fees",
    "text": "Families with 3 or more members get 20% off their total yearly fee.",
    "struck": false,
    "status": "planned",
    "since": "—",
    "verify": "test",
    "decisions": ["D00006"],
    "source": null,
    "rationale": {
      "reason": "The club wants to keep large families as members; families had left because the total cost was too high.",
      "basis": "stated",
      "origin": "E00002"
    },
    "requirements": ["E00002.R1"],
    "events": ["E00002"]
  }
}
```

`data` depends on `kind`:

| `kind` | `data` holds |
|---|---|
| `rule` | id, text, status (`planned`, `implemented`, `shortcut`, `removed`), since, verify, decisions, source (fixed requirements), rationale (reason, basis, origin), requirements, events |
| `decision` | id, title, owner, status, date, version, origin, supersedes, supersededBy, rules, sections (Context, Decision, Consequences, Alternatives considered) |
| `event` | id, kind (`feature`, `architecture`, `baseline`, `rebuild`), title, date, source, areas, rules, requirements … |
| `question` | id, area, title, select, options, suggested, answer, answerState, context, evidence |
| `area`, `layer` | id, title, description, keywords, purpose |
| `rationale` | rules covered, reason, basis, origin |
| `golden` | id, area and the parsed `case.json` |
| `file` | the path (and line) only |

An unknown reference exits with `1` and prints the error document (with `--json`):

```json
{
  "schema": "sdd-amber/error",
  "schemaVersion": 1,
  "error": {
    "code": "unknown-ref",
    "message": "no rule nope-1",
    "ref": "rule:nope-1"
  }
}
```

## The bulk interface: `sdd-amber export --json`

`export` prints the whole blueprint as one document: `areas`, `layers`, `rules`, `rationale`, `decisions`, `events`, `requirements`, `questions`, `comparisons` and `links`. Every entry has its `ref`; `links` lists the relations in both directions as `{ "from", "to", "type" }`:

```text
{ "from": "area:api", "to": "rule:api-1", "type": "has-rule" }
{ "from": "rule:api-1", "to": "area:api", "type": "rule-of" }
```

For the club project it holds 6 areas, 6 layers, 45 rules, 13 decisions, 2 events, 3 requirements, 3 questions and 346 links. A system that mirrors the blueprint loads this once and refreshes it when `.amber/.state/log.jsonl` grows ([recipes.md](recipes.md), recipe 4).
