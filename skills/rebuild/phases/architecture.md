# Step 1 — architecture (full technical design)

**Who acts:** `sdd-amber:amber-architect` in **rebuild mode** (model `architect`).

**Inputs from `next`:** `inputs.comparison` and `inputs.decision` (the winning comparison and its decision record, or `null`), `inputs.buildOrder`, `inputs.oldCode` (`reference-only` or `none`), `inputs.source` (path of the old code, only when reference-only).

`inputs.material`: files the user added to `.amber/rebuild/import/`, including `choices.md`.

**Task text for the agent:**
> Mode: rebuild. Build order: `<inputs.buildOrder>`. Winning variant: `<comparison folder / decision>` (or "none: layers/tech is kept; fill gaps only"). Old code: `<inputs.oldCode>` at `<inputs.source>`.
> Elaborate the winner into the full technical design. Read `overview.md`, all specs including `Rationale` (decision histories only when needed), the layers set to keep, the previous content of layers set to free (as history, not as requirements), and the old code only as reference. Decide language, frameworks, structure, area-to-module mapping, data storage and migration of existing data, the test framework, the golden adapter, the API export and linting tools.
> Write everything into `layers/tech` as rules and decision records with `Origin: ai` (use `sdd-amber decision new`). For every layer set to *free*, rewrite the layer's `spec.md` to the new truth: rules that no longer apply get status `removed`, old decisions are superseded by new records; never delete records. Alternatives considered come from the comparison.
> Set in `.amber/amber.json`: `areaPaths` for every area in the build order, `testPaths`, `testCommand`, `testReport` = JUnit XML (`{"format": "junit", "path": …}`), `lintOnEdit`, `lintRules`, `lintCheckCommand` per `layers/linting`, `goldenCommand` and `apiExportCommand` where golden cases or an API contract exist, and `rebuild.protectedPaths` (the test-runner configuration files that decide which tests run and how results are reported).
> Read every file of `<inputs.material>` first. A wish about technology or design in `choices.md` is **binding**; what it marks "Keep" stays. Record a prescribed technology as a decision with `Origin: user`. When the language changes, replace the tools named under "Current tools" in `layers/linting`, even if that layer is kept. If the material contradicts a rule, the rule wins; note the contradiction in the inbox.

**May read:** the whole blueprint; the old code **only** this agent and only with `reference-only`. **May write:** only inside `.amber/` (not script-owned files).

**Gate (CLI):** `layers/tech/spec.md` has at least one non-removed rule; `areaPaths` for every area, `testPaths`, `testCommand`, JUnit `testReport`, `lintOnEdit`, `rebuild.protectedPaths` present (`goldenCommand`/`apiExportCommand` when needed); `validate` passes. On passing the CLI records command trust for the new commands.

**Result format:** short result block with the chosen technology, mapping and configured commands.
