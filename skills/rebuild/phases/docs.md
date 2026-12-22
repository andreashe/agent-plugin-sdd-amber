# Step 7 — docs

**Who acts:** `sdd-amber:amber-implementer` (model `implement`).

**Inputs from `next`:** `inputs.assumptionsFile` (`.amber/inbox/rebuild-assumptions-<date>.md`), `inputs.report`, `inputs.material` (files the user added for the rebuild).

**Task text for the agent:**
> Generate `docs/` and the root `README.md` according to `layers/docs` (and the documentation rules of the specs). Describe the software as built, from the blueprint and the code. Then write `<inputs.assumptionsFile>` in the inbox format with the inbox header (front matter with `source: rebuild`, `date`, `kind: note`, `areas`): every assumption you made during the rebuild (one entry each; the file must exist even if there are none: then say "No assumptions."). Do not change tests or protected files.
> `<inputs.material>` lists files the user added for this rebuild. Read those that concern this task. They add detail; the rules and `layers/tech` win over them.

**May read:** the project and the blueprint. **Not** the old code. **May write:** the project outside `testPaths`, locked files and `rebuild.protectedPaths`; `.amber/inbox/**`.

**Gate (CLI):** `README.md` exists; the assumptions file exists (newer than the run start); all tests still pass; fingerprints unchanged.

**Result format:** short result block (docs written, number of assumptions).
