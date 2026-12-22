# Step 3 — green (code of one area)

**Who acts:** `sdd-amber:amber-implementer` (model `implement`). One step per area, right after its red step.

**Inputs from `next`:** `inputs.area`, `inputs.rules`, `inputs.testDoubtFile`, `inputs.material` (files the user added for the rebuild).

**Task text for the agent:**
> Area `<inputs.area>`. Implement until all tagged tests of the area pass. **You must not modify test files** (the guard denies writes under `testPaths`, locked files, protected paths and the blueprint). Follow `layers/tech`, the area's spec and the decisions it names. Do not use the old code. If you believe a test is wrong, write `<inputs.testDoubtFile>` (what the test expects, why it contradicts the rule) and move on. Never tick checkboxes: only the CLI does.
> `<inputs.material>` lists files the user added for this rebuild. Read those that concern this task. They add detail; the rules and `layers/tech` win over them.

**May read:** the project, the blueprint, the tests. **Not** the old code. **May write:** the project outside `testPaths`, locked files and `rebuild.protectedPaths`; `.amber/inbox/**`.

**Gate (CLI):** all tagged tests of the area pass; no previously passing tagged test fails; fingerprints of locked test files and the protected hashes are unchanged. On passing the CLI ticks the rules in `rebuild-progress.md` and restores their original status (`implemented` or `shortcut`).
After `maxAttempts` failures this area is marked `blocked` (its rules stay unchecked) and the run goes on with the next area.

**Result format:** short result block (files changed, tests passing, test doubts).
