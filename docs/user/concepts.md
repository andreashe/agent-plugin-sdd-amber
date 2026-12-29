# Concepts

This page explains the ideas behind sdd-amber. The examples come from `examples/club-manager`.

## The problem

Source code only records *how* something works. It does not record *what* the software must do and *why*. When someone rewrites the software from the old code, every accident in the code looks like a requirement. sdd-amber writes the *what* and the *why* down in a separate place, in plain language: the blueprint.

```
 code      = how   (can be thrown away and rewritten)
 blueprint = what + why   (stays, grows with the project)
```

## The blueprint

The blueprint is the folder `.amber/` in your project. You commit it with the rest of the project. The directory that contains `.amber/` is the project root.

```
.amber/
├── amber.json                 settings
├── README.md                  rules for Claude (the "rulebook")
├── behavior/                  WHAT the software does, per area
│   ├── overview.md            the list of areas
│   └── fees/
│       ├── spec.md            the rules of the area
│       ├── decisions/         why choices were made
│       ├── attachments/       literal material (formats, samples)
│       └── examples/          golden cases: input and expected output
├── layers/                    HOW it looks and is built, per layer
│   ├── design/  tech/  copy/  operations/  docs/  linting/
├── audit/                     what was asked for and what was decided
└── inbox/                     everything not yet decided
```

## What and why versus how: the litmus test

Ask of every sentence you put into a spec:

> Would this sentence still be true if someone rewrote the code from scratch, even in another programming language?

If yes, it belongs in the spec. If no, it is implementation.

| Belongs in the spec | Does not |
|---|---|
| A child pays 30 EUR per year. | `calculateFee()` uses a dictionary lookup. |
| Members without an IBAN are left out of the bank export. | The export loops over `members` and skips `None`. |

## Areas and layers

An **area** is a topic of the software's behavior: `members`, `fees`, `events`. A rebuild always carries areas over. Club Manager also has three technical areas: `data` (what must survive), `api` (the interfaces it offers) and `integrations` (external things it uses).

A **layer** is a cross-cutting topic: `design`, `tech`, `copy`, `operations`, `docs`, `linting`. For a rebuild you decide per layer: keep it, or set it free. `tech` is usually free, because a stronger model may choose better technology.

Claude finds the right area through `behavior/overview.md`, which lists areas with keywords. It never loads the whole blueprint.

## Rules and IDs

A rule is one row in the table of a `spec.md`. This is the start of the fees area of the example:

```
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| fees-1 | A child pays 30 EUR per year. | implemented | 1.0.0 | test | — |
| fees-3 | Members joining from July onwards pay half the yearly fee in their join year. | implemented | 1.2.0 | test | D00003 |
| fees-4 | ~~Fees are billed pro rata per month.~~ | removed | 1.0.0 | test | D00001, D00003 |
| fees-7 | Families with 3 or more members get 20% off their total yearly fee. | planned | — | test | D00006 |
```

- **ID**: `<area>-<n>`. Permanent. It is never reused or renumbered. A changed rule gets a new ID, and the old one is struck through and marked `removed`.
- **Status**: `planned` (written, not yet verified), `implemented` (built and verified: by a passing test, or by a review for `Verify: review` rules), `shortcut` (built, but a known shortcut, see below), `removed`. A `planned` rule is usually not built yet, but the status does not say so for certain: code can exist that has no tagged test or has not been reviewed, for example after the blueprint was added to existing code. To find out, write a tagged test and run `sdd-amber rules promote <id>`, or review the code for a `review` rule.
- **Since**: the version in which the rule became real. `—` while planned, `unreleased` until the next release.
- **Verify**: `test` (a behavior test proves it) or `review` (a person or a review agent judges it, for example a performance wish or a tone of voice).
- **Decision**: the decision records that explain the rule.

Rule statuses are never edited by hand. `sdd-amber rules promote <id>` runs the tests and sets `implemented` only for rules whose tagged tests pass. A `Verify: review` rule needs a look and the place that shows it: `sdd-amber rules promote <id> --reviewed --evidence src/fees/invoice.py:12-30`. In an `implement` run the reviewer does this by itself. Tests carry the rule ID in square brackets in their name, for example `[fees-3] half fee from July`.

A **shortcut** is a rule that describes a deliberate compromise, for example members-6: the billing address is one line of text (decision D00004). A rebuild may improve a shortcut.

## Rationale: where the business reasons are kept

Every `spec.md` has a `Rationale` table. It records why rules exist, in business terms:

```
| Rules | Reason | Basis | Origin |
|---|---|---|---|
| fees-3, fees-4 | Members who join late in the year should not pay for months they cannot use; two tiers keep the billing simple for the treasurer, which monthly billing did not. | stated | D00003 |
| fees-5 | A member who left must not receive an invoice for a year in which they no longer belong to the club. | derived | E00001 |
| fees-1, fees-2 | — | not stated | E00001 |
```

`Basis` is `stated` (you said it), `derived` (obvious from comments, tests or context) or `not stated`. Claude never invents a reason. `status` lists rules whose reason is not stated, so you can fill the gap when you know it. A rebuild reads the rationale, so it can serve the reason where the old solution no longer fits.

## Fixed requirements

A fixed requirement is something you demanded literally, for example "the bank export uses format XYZ exactly". It has an ID `<area>-F<n>`, a `Source` (who said it and when), and often a file under `attachments/`. A rebuild must keep fixed requirements exactly. Everything Claude chose on its own may be improved.

```
| fees-F1 | The bank export uses format XYZ exactly as in `attachments/bank-xyz.md`. | implemented | 1.1.0 | test | user instruction, session 2026-03-10 |
```

## Decisions and superseding

A decision record is one file, `D<nnnnn>-<title>.md`, in `decisions/` of an area or layer. It has Context, Decision, Consequences and Alternatives considered. Records are never rewritten or deleted. To change a choice you write a new record that supersedes the old one. In the example, D00003 (half fee from July) supersedes D00001 (monthly pro rata billing).

`Origin: user` means you made the choice. `Origin: ai` means Claude did, and a rebuild may revisit it. Never choose a decision ID by hand: `sdd-amber decision new --area fees --title "..."` allocates it.

## The inbox

`.amber/inbox/` holds everything not yet decided: your notes and wishes, findings from `extract` and `review`, and questions. Nothing uncertain goes straight into a spec. `/sdd-amber:resolve` processes the inbox. The goal is an empty inbox.

| File | Purpose |
|---|---|
| `requests.md` | Write new wishes here, in your own words. |
| `questions.md` | Questions Claude needs answered. Edit the `Answer:` lines. |
| other `*.md` | Notes, findings and reports. |

## Precedence

When sources disagree, the higher one wins:

```
spec.md (current truth)  >  decisions/ (history and reasons)  >  everything else
```

`CHANGELOG.md`, `docs/` and the source code are outputs of the blueprint. They are never a source for it.

## Where to go next

- [phases.md](phases.md): the lifecycle and which skill to run when.
- [traceability.md](traceability.md): the audit trail.
