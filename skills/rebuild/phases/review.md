# Step 6 — review (optional; only when `review-at-end: yes`)

**Who acts:** `sdd-amber:amber-reviewer` (model `review`), following the procedure of the `review` skill.

**Inputs from `next`:** `inputs.reportFile` (`.amber/inbox/review-<date>.md`).

**Task text for the agent:**
> Run the review procedure described in `${CLAUDE_PLUGIN_ROOT}/skills/review/SKILL.md` and its checklist for the whole project (all areas): compare the new code, tests and docs with the specs, the decisions and the review checklist. Write the report to `<inputs.reportFile>` in the inbox format. Findings are inbox items for `resolve`; never change code or the blueprint.

**May read:** the project and the blueprint. **Not** the old code. **May write:** only `.amber/inbox/**`.

**Gate (CLI):** a review report from this run exists in `.amber/inbox/` (`review-*.md`, newer than the step start).

**Result format:** short result block (counts of findings by kind).
