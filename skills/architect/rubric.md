# Rubric for architecture variants

Used by the `amber-judge` agent. You score every surviving variant of one comparison on the criteria K2–K8, on a
scale of 1 to 5. Anchors are given for 1, 3 and 5; use 2 and 4 for anything in between. The CLI computes the
weighted result, the agreement between passes and the winner — you only score.

## Input (read only these files)
1. this rubric;
2. `brief.md` — the problem, the rules in scope, the constraints, the change scenarios S1…;
3. the variant files in the order the task gives you (`variant-<x>.json`);
4. `metrics.json` — structural facts computed by the CLI. Use them; do not re-count.

Never read code, specs, decision records or anything else.

## Knock-out K1 — requirement coverage (not scored)
The CLI has already excluded every variant that leaves a rule in scope unassigned. You check the other half:
a variant must not contradict a constraint listed in `brief.md` (an `Origin: user` decision or a fixed
requirement). If it does, still score it, and add it to `constraintViolations` with one sentence that names the
constraint (its `D<nnnnn>` or `<area>-F<n>` ID) and the part of the variant that contradicts it.

## Criteria

| ID | Criterion | 1 | 3 | 5 | Default weight |
|---|---|---|---|---|---|
| K2 | Coupling | many direct, synchronous dependencies; components reach into each other's data | moderate dependencies, some shared data | few dependencies, through narrow interfaces | 15 |
| K3 | Cohesion | components mix unrelated responsibilities | mostly clear, a few mixed components | every component has one clear responsibility | 15 |
| K4 | Complexity | far more components, interfaces and connections than the rules in scope need | somewhat more than needed | the smallest structure that covers the rules cleanly | 15 |
| K5 | Dependency structure | cycles, or several layer violations | no cycles, one or two layer violations | no cycles, no layer violations | 10 |
| K6 | Change effort (scenarios) | typical scenarios touch many components | typical scenarios touch two or three components | typical scenarios touch one component | 20 |
| K7 | Testability | components can only be tested together or through the UI | most components testable in isolation | every component testable in isolation through its interfaces | 15 |
| K8 | Build effort (structural) | many new components and interfaces | a moderate number | few new components and interfaces | 10 |

The weights are configurable in `amber.json` → `architecture.weights` (`coupling`, `cohesion`, `complexity`,
`dependencies`, `changeEffort`, `testability`, `buildEffort`). You do not need them; the CLI applies them.

## The metric rule (K5, K6, K8)
These three criteria follow the metrics. `metrics.json` → `variants.<x>.anchors` gives the expected score:

- **K5** — a cycle, or three or more layer violations → 1; one or two layer violations → 3; none → 5.
- **K6** — average number of touched components per scenario (`scenarioAverage`): ≤ 1 → 5, ≤ 1.5 → 4, ≤ 3 → 3,
  ≤ 4 → 2, more → 1.
- **K8** — new components + new interfaces (`buildEffort`): ≤ 2 → 5, ≤ 4 → 4, ≤ 7 → 3, ≤ 10 → 2, more → 1.

You may deviate from the anchor by **at most one point**, and only with a reason in the evidence (for example a
scenario whose touched components are trivial adapters). A larger deviation makes the CLI reject your whole file.
K2, K3, K4 and K7 are your judgment.

## Evidence (mandatory)
Every score has one or two sentences of evidence that name concrete parts **of the variant being scored**:
components, interfaces, dependencies (`BillingExport -> FeeCalculator`), external dependencies or layers.
Example: "`BillingExport` calls `FeeCalculator`, `MemberStore` and `BankClient` directly (sync)."

The CLI checks every score file:
- every name in backticks must exist in that variant (rule IDs like `fees-1`, decision IDs and scenario IDs are
  allowed too); arrows, commas and "via" separate names inside one pair of backticks;
- a PascalCase name that belongs to **another** variant must not appear in this variant's evidence — compare
  variants only through the scores, not in the text;
- each evidence names at least one part of the variant.

A file that fails any check is rejected as a whole and the judge is run once more.

## Fairness
- Judge each variant on its own merits against the anchors, not against the order in which you read them. The
  CLI runs a second pass in reverse order to cancel order effects.
- Prefer the evidence in the files over impressions from titles or summaries.
- Do not reward length. A short variant that covers the rules cleanly is better on K4 and K8.

## Score file format
Write exactly one file, `scores-<pass>.json`, in the comparison folder:

```json
{
  "pass": 1,
  "order": ["a", "b", "c"],
  "variants": {
    "a": {
      "K2": { "score": 4, "evidence": "`BillingExport` reaches `FeeCalculator` only through `FeeQuery`." },
      "K3": { "score": 4, "evidence": "…" },
      "K4": { "score": 3, "evidence": "…" },
      "K5": { "score": 5, "evidence": "…" },
      "K6": { "score": 4, "evidence": "…" },
      "K7": { "score": 4, "evidence": "…" },
      "K8": { "score": 4, "evidence": "…" }
    }
  },
  "constraintViolations": { "c": "Contradicts D00012 (keep PostgreSQL): `DocStore` replaces the database." }
}
```

- `pass` and `order` are the values given in your task; `variants` contains exactly the variants you were given;
  every variant has all seven criteria with an integer score 1–5 and a non-empty evidence text.
- `constraintViolations` is optional; leave it out when no variant contradicts a constraint.
- No other keys, no comments, valid JSON.
