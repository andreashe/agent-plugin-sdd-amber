# Step 5 — verify (verifier plus hard checks)

**Who acts:** `sdd-amber:amber-verifier` (model `verify`, fresh context).

**Inputs from `next`:** `inputs.verdicts` (`.amber/rebuild-verdicts.json`), `inputs.items` (every item that needs a verdict: `Verify: review` rules, rules of the kept layers, fixed requirements).

**Task text for the agent:**
> Check what scripts cannot check, one item at a time: `<inputs.items>`. For each give `pass`, `fail` or `unverified`, a one-line reason and the evidence (file and line). Write `.amber/rebuild-verdicts.json` in the schema `rebuild-verdicts` (see `templates/schemas/rebuild-verdicts.schema.json`). Never mark `pass` without evidence. Open points go to `.amber/inbox/`.

**May read:** the whole new project and the blueprint. **Not** the old code. **May write:** only `.amber/rebuild-verdicts.json` and `.amber/inbox/**`.

**Gate (CLI):** runs all hard checks and writes `inbox/rebuild-report-<date>.md`: every `Verify: test` rule passes (`progress --verify`), test fingerprints and protected hashes unchanged, API contract diff, golden files, fixed requirements, the verdicts, open test doubts and blocked areas, the source's open inbox items when `inbox-override: yes`. Result (in `next`'s `result`): `passed`, `passed-with-unverified` or `failed`. `failed` is a failed attempt: a `repair` step follows, then verify runs again; after `maxAttempts` the run is `blocked`.

**Result format:** short result block (counts of pass/fail/unverified).
