# Requirement coverage

This page shows how another system finds out which requirements are covered. A **requirement** is one checkable expectation taken from a request, for example `E00002.R1`. "Covered" can mean three things:

| Question | Where the answer is |
|---|---|
| Is there a rule for it? | `requirements[].rules` in the audit index |
| Is it built? | `requirements[].status` in the audit index |
| Is it proven? | `sdd-amber audit coverage` |
| Which test result belongs to which requirement? | the audit index combined with `status --run-tests` |

```mermaid
flowchart LR
  E["feature<br/>E00002"] --> R["requirement<br/>E00002.R2"] --> U["rule<br/>members-4"] --> T["test tagged<br/>[members-4]"]
  A["audit status --json"] -.-> E
  A -.-> R
  A -.-> U
  S["status --run-tests --json"] -.-> T
```

All examples use the project `examples/club-manager`.

## The quick look

```
$ sdd-amber audit status
E00002 Family discount [partial] 1/3 requirements done, 3 rules
rules without origin: 1
features: 1 (0 done, 1 partial, 0 planned, 0 dropped)
```

One of three requirements is built. `--open` lists only features that are not done, `--feature E00002` only one feature.

## Is everything in the next release proven?

```bash
sdd-amber audit coverage --run-tests --json
```

Exit code `0`: every requirement is proven. `1`: there are gaps. `3`: the tests could not run. The command looks at the features that bring something new into the next release; `--all` looks at all of them. A gap looks like this:

```json
{ "id": "E00002.R1", "state": "open", "rules": ["fees-7"],
  "gaps": [{ "rule": "fees-7", "reason": "not built, or built without proof (status planned)" }] }
```

| `state` | Meaning |
|---|---|
| `proven` | every rule is built and has a tagged test, or a confirmed place in the project for rules that a review checks |
| `open` | something is missing; `gaps` says what |
| `accepted` | a person released it with this gap |
| `dropped` | all its rules were removed |

`.amber/status.json` has the same numbers under `coverage`, without running tests. `/sdd-amber:release` stops while a requirement is `open` ([what to do then](../user/traceability.md#question-3-is-everything-i-asked-for-built-and-proven)).

## Which requirements are built

```sh
sdd-amber audit status --json | jq -r '.features[].requirements[] | [.id, .status, (.rules | join(","))] | @tsv'
```

```text
E00002.R1	planned	fees-7
E00002.R2	done	members-4
E00002.R3	planned	fees-8
```

| Status | Meaning |
|---|---|
| `done` | all its rules are `implemented` or `shortcut` |
| `partial` | some of them are |
| `planned` | none is |
| `covered` | the rules existed before the request and are implemented |
| `dropped` | its rules were removed, or a later event drops the feature |

The committed file `.amber/audit/index.json` holds the same data and needs no command. **`done` says that the rules are built. It does not say that the tests pass today.** That is the next section.

## Which requirements are proven by tests

Two documents are needed: the audit index, and a status with a fresh test run. `--run-tests` runs the project's test command. The script needs `jq`.

```sh
sdd-amber audit status --json > audit.json
sdd-amber status --run-tests --json > status.json

jq -r --slurpfile status status.json '
  $status[0].details as $d
  | [$d.areas[].withoutTest[]] as $untested
  | ($d.tests.mode == "precise" and $d.tests.ran and $d.tests.unverified == null) as $reliable
  | .features[] as $feature
  | ($feature.rules | map({key: .id, value: .}) | from_entries) as $rules
  | $feature.requirements[] as $req
  | $req.rules[]
  | $rules[.] as $rule
  | (if   $rule.status == "removed"                      then "removed"
     elif $rule.status == "planned"                      then "not built"
     elif $rule.verify == "review"                       then "review"
     elif ($untested | index($rule.id)) != null          then "no test"
     elif $reliable | not                                then "unverified"
     elif ($d.tests.failing | index($rule.id)) != null   then "failing"
     else "proven" end) as $proof
  | [$req.id, $req.status, $rule.id, $rule.status, $proof] | @tsv' audit.json
```

One line per requirement and rule: requirement, its status, rule, rule status, proof.

```text
E00002.R1	planned	fees-7	planned	not built
E00002.R2	done	members-4	implemented	proven
E00002.R3	planned	fees-8	planned	not built
```

| Proof | Meaning | What to do |
|---|---|---|
| `proven` | the rule is built, has a tagged test, and all its tests passed in this run | nothing |
| `failing` | a tagged test failed, was skipped or did not run | fix the code |
| `no test` | the rule is built, but no test carries its ID | write a tagged test |
| `review` | the rule is marked `Verify: review`; a script cannot check it | a person or `/sdd-amber:review` checks it |
| `unverified` | the tests did not run (no `testCommand`), or there is no JUnit report (`tests.mode` is `coarse`) | configure `testCommand` and `testReport` |
| `not built` | the rule is `planned`: not yet verified, so it counts as not built | `/sdd-amber:implement`; if the code already exists, write a tagged test and run `sdd-amber rules promote <id>` |
| `removed` | the rule no longer applies | nothing |

A requirement is fully proven when all its rules, except the removed ones, are `proven`. Never count `unverified` as proven. For `review` rules this table has no test result; `audit coverage` tells whether a reviewer confirmed them.

## Look at one requirement

```sh
sdd-amber get req:E00002.R1 --json      # the requirement
sdd-amber get rule:fees-7 --json        # its rule: text, reason, status, decisions
```

The other direction works too: `data.requirements` of a rule names the requirements it comes from. See [references.md](references.md).

## What this does not show

- **Rules without a request.** Rules taken over from existing code by `extract` belong to a `baseline` event and have no requirement. They are not in the table. `status` counts them, and `details.areas[].withoutTest` lists those without a test.
- **Rules without an origin.** `rulesWithoutOrigin` in the audit index lists rules that no event mentions, here `events-5`.
- **Line coverage.** sdd-amber knows which rule has a passing test, not which lines of code a test runs. Use your language's coverage tool for that.

## In a CI job

The gate in [recipes.md](recipes.md) (recipe 5) checks the blueprint and the tests. To fail also when something built is not proven, search the output of the script above, saved as `coverage.tsv`:

```sh
! grep -E '(failing|no test|unverified)$' coverage.tsv
```

## See also

- [audit-index.md](files/audit-index.md): every field of the audit index.
- [../user/traceability.md](../user/traceability.md): how requirements, rules and events are linked, for users.
