# Step 1 — variants (architecture comparison, design)

**Who acts:** agent `sdd-amber:amber-architect` (model from `next`), comparison mode. Runs only when `layers/tech` is *free* (otherwise the step is `skipped` and never shown).

**Inputs from `next`:** `inputs.comparison` (ID `A<nnnnn>`), `inputs.folder` (comparison folder, `.amber/layers/tech/comparisons/A<nnnnn>`), `inputs.next` (the comparison's own next action: `design` or `repair`, with `problems` on repair).

`inputs.material`: files the user added to `.amber/rebuild/import/`, including `choices.md`.

**Task text for the agent:**
> Mode: comparison. Comparison folder: `<inputs.folder>`. Topic: overall architecture. Areas and rules in scope: all areas of the build order and all their non-removed rules and fixed requirements (the folder's `brief.md` already lists them). Write `brief.md` (problem, rules in scope, constraints, 3–5 change scenarios from the planned rules and the most likely extensions named in the specs), then up to `architecture.maxVariants` genuinely different variants `variant-a.json` … in the variant format of your instructions. Fewer variants when there are fewer real options. No code. Old code only as reference and only if `old-code: reference-only`.
> Read every file of `<inputs.material>` first. A wish about technology or design in `choices.md` is **binding**: list each one under the constraints of `brief.md`; every variant keeps to it, and what `choices.md` marks "Keep" stays. The material never changes a rule.

On a repair attempt (`inputs.next.action` is `repair`, or `lastFailure` is set) add: "Repair: these problems excluded every variant: <lastFailure or inputs.next.problems>. Fix the brief or the variants; do not lower the scope."

**May read:** `overview.md`, specs and `Rationale`, layers set to keep, the previous `layers/tech` as history, the old code (reference-only, architect only). **May write:** only inside the comparison folder (`.amber/` rule of the architect).

**Gate (CLI):** runs `arch metrics`: variants valid and covering all rules (knock-out K1). One viable variant → the comparison goes straight to `record` and the judge steps are skipped. All variants excluded → one repair attempt, then the run is `blocked`.

**Result format:** the agent's short result block (RESULT, files, open points). Open points go to the inbox by the agent's own rules.
