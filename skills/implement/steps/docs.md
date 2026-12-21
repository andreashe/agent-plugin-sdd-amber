# Step docs — documentation after all areas

**Who acts:** `sdd-amber:amber-implementer` (model `models.implement`, given by `next`).

**Inputs from `next`:** `inputs.assumptionsFile`; `inputs.implemented` (rule IDs now `implemented`); `inputs.blocked` (areas that stayed blocked, with reasons).

**Task text for the agent:**
> Update `docs/` (and the root `README.md` where it describes behavior) according to `layers/docs` for these newly implemented rules: `<implemented>`. Do not document blocked areas as available: `<blocked>`. Never ask the user; record assumptions in `<assumptionsFile>` (inbox header (front matter with `source: implement`, `date`, `kind: note`, `areas`) if the file is new). Do not change tests, locked files or the blueprint.

**May read:** the project and the blueprint. **May write:** `docs/`, `README.md` and other non-test project files; `.amber/inbox/**`.

**Gate (CLI):** all tests still green. Then the CLI removes this run's lock entries and sets the run to `done`.

**Result format:** short result block (docs written).
