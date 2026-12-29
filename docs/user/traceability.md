# Traceability: the audit trail

The audit trail in `.amber/audit/` answers two questions at any time, for people and for other software:

1. **What did I ask for, and is it done?**
2. **Why does the software have this architecture?**

`spec.md` stays the current truth and `decisions/` hold the reasons per choice. The audit trail is the history at the level of your requests.

## Events

The audit trail is a folder of numbered files, one per event: `E<nnnnn>-<kind>-<title>.md`. An event is created once and never edited or deleted. A later change to a feature is a new event that refers to the earlier one. IDs come only from the CLI. You cannot write into `audit/` by hand (the guard denies it).

### The five kinds

| Kind | Created when | By |
|---|---|---|
| `feature` | A request for new behavior leads to new rules. | Claude (path A) or `resolve` (path B) |
| `feature-change` | You change or drop an earlier feature. `Relates to` names the earlier event. | Claude or `resolve` |
| `baseline` | `resolve` writes rules confirmed from `extract` (existing behavior). One per round. | `resolve` |
| `architecture` | An architecture comparison is recorded, or you prescribed a technology literally. | `arch record`, or Claude |
| `rebuild` | A rebuild finishes: source version, layer choices, models, verification result, report link. | the rebuild CLI |

Bug fixes and changes that alter no rule get no event.

## Never your words

An event never contains your wording. It contains a fresh, neutral summary and requirements in new words. Instead of copying, it points to the source: `Source: prompt`, or the archived inbox note with line numbers (`request-2026-12-21-1.md lines 1-2`). The archived note keeps your original text for as long as you keep the archive. The audit does not depend on it. This keeps the record clean and avoids copying secrets or private remarks into the history.

## Atomic requirements and the chain

Every request is split into **atomic requirements**: one verifiable expectation each, deduplicated, in clear words. Each has an ID `E<nnnnn>.R<n>`. You are not asked to confirm the list. You can read it in the event and change it through a new note.

```mermaid
flowchart LR
  A["source line<br/>(your note)"] --> B["requirement<br/>E00002.R1"] --> C["rule<br/>fees-7"] --> D["test<br/>[fees-7] test name"]
```

The CLI checks the links in both directions. A requirement without a rule, or a rule claiming a requirement that does not exist, is a validation error.

The real event E00002 of the example:

```
# E00002 – Family discount

- Kind: feature
- Source: prompt
- Areas: fees, members
- Rules: fees-7, fees-8, members-4
- Decisions: D00006

## Summary
A discount for large families on the yearly fee, where children count towards the family size.

## Business reason
The club wants to keep large families as members; several families left because the total fee was too high. (stated)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00002.R1 | A family of at least three members receives a 20% reduction of its total yearly fee. | see business reason | prompt | fees-7 |
| E00002.R2 | Children are members of the family for this reduction. | Families with children are the group that left because of cost. | prompt | members-4 |
| E00002.R3 | The reduction is calculated after the half-year reduction of members who joined late in the year. | see business reason | prompt | fees-8 |

## Readiness
Path A, checked by Claude. Decided by default: the family discount is applied after the half-year reduction.
```

## Status is computed

The status of a feature is never written into the event, because events never change. The CLI computes it from the current rule statuses of the feature's rules:

| Feature status | When |
|---|---|
| `done` | every non-removed rule is `implemented` or `shortcut` |
| `done-with-shortcuts` | `done`, with at least one `shortcut` |
| `partial` | at least one rule is `implemented` or `shortcut`, but not all |
| `planned` | none is |
| `dropped` | every rule is `removed`, or a `feature-change` event drops the feature |

A requirement gets its status in the same way from its own rules: `done`, `partial`, `planned`, `dropped`, or `covered` (all its rules existed before the request and are implemented).

## Question 1: what did I ask for, and is it done?

```
/sdd-amber:status
sdd-amber audit status
sdd-amber audit status --open       # only features that are not done
sdd-amber audit show E00002         # the event
```

Real output on the example:

```
$ sdd-amber audit status
E00002 Family discount [partial] 1/3 requirements done, 3 rules
rules without origin: 1
features: 1 (0 done, 1 partial, 0 planned, 0 dropped)
```

Reading it: of the three requirements, one is done (R2, the rule `members-4` is implemented). R1 and R3 wait for `fees-7` and `fees-8`. "Rules without origin" counts rules that no event mentions (here `events-5`). The Stop hook reminds Claude to record them.

## Question 2: why this architecture?

An `architecture` event records the question, the winner, the scores and the link to the comparison folder `layers/tech/comparisons/A<nnnnn>/` and to the decision record. Run `sdd-amber audit status` for the count, or open the event. See [architecture-comparison.md](architecture-comparison.md).

## Question 3: is everything I asked for built and proven?

```sh
sdd-amber audit coverage              # features of the next release
sdd-amber audit coverage --run-tests  # the same, and run the tests now
sdd-amber audit coverage --all        # all features, also old ones
```

You do not have to run it: the plugin checks at three points and stops when something is missing.

| When | What is checked | What happens with a gap |
|---|---|---|
| `resolve` | Every line of your wish leads to a requirement or has a stated reason. A second agent compares your line with the rules made from it. | It is corrected once. If the agents still disagree, you get a question and the wish stays in the inbox. |
| `implement` | The reviewer names file and lines for every rule **of this run**. Older rules are not checked again. | A rule that is not met becomes a finding and is fixed. |
| `release` | Every requirement of the features in this release is proven. | The release stops and lists the gaps. |

A requirement is **proven** when all its rules are built and each has a tagged test, or, for `Verify: review` rules, a place in the project that still looks the way it did when it was reviewed.

What to do with a gap:

| Reason shown | Do |
|---|---|
| `not built, or built without proof` | `/sdd-amber:implement` |
| `no tagged test` | ask Claude for a test with the rule ID in its name |
| `reviewed without a named place`, `the reviewed place changed since` | the next `implement` run checks it again; or look yourself and run `sdd-amber rules promote <rule> --reviewed --evidence <file>:<line>` |
| `the reviewer says it is not met` | fix it, then the same command as above |
| `its tests do not notice changes of the code` | write a stricter test, then the same command as above |

You can release with a gap. Name each open requirement: `sdd-amber changelog --apply 1.3.0 --accept-open E00005.R2`. A wish with open lines can be archived with `sdd-amber inbox archive <file> --accept-gaps`. Both are written down, and no skill does this for you.

**What this cannot promise.** The meaning is judged by a language model. A second one can misread a sentence in the same way as the first. And a passing test proves only what it checks. For the few requirements that must never be wrong, read the rule text yourself.

## Files

| File | What |
|---|---|
| `audit/E<nnnnn>-*.md` | One event each. |
| `audit/index.md` | A readable overview, generated. |
| `audit/index.json` | The same, as data, generated. Other software reads this. |
| `audit/evidence.json` | What the reviewer confirmed, with file and lines, and the gaps you accepted. |

The index files are written by `sdd-amber index`, the evidence by the commands above. Do not edit them, but commit them.

## For other software: audit/index.json

`audit/index.json` has the `schema` `sdd-amber/audit-index`. Fields are only ever added within `schemaVersion` 1. Top-level keys: `features`, `architecture`, `baselines`, `rebuilds`, `rulesWithoutOrigin`, `summary`. Feature status is one of the values above. Each feature has `event`, `title`, `date`, `source`, `summary`, `businessReason`, `status`, `requirements` (with `id`, `text`, `rules`, `status`) and `rules` (with `id`, `status`, `rationale`).

A short Python script that lists the open requirements:

```python
import json

index = json.load(open(".amber/audit/index.json", encoding="utf-8"))
for feature in index["features"]:
    if feature["status"].startswith("done"):
        continue
    open_requirements = [r["id"] for r in feature["requirements"] if r["status"] not in ("done", "covered")]
    print(f'{feature["event"]} {feature["title"]} [{feature["status"]}] open: {", ".join(open_requirements)}')
```

Output on the example:

```
E00002 Family discount [partial] open: E00002.R1, E00002.R3
```

The index is refreshed by `sdd-amber index` and by other commands that change the blueprint. Run `sdd-amber audit status --json` when you want live data. How to combine it with test results: [requirement-coverage.md](../integration/requirement-coverage.md). More on reading the blueprint from other systems: [integration documentation](../integration/index.md).
