# Step green — code of one area

**Who acts:** `sdd-amber:amber-implementer` (model `models.implement`, given by `next`).

**Inputs from `next`:** `inputs.area`; `inputs.rules` = `[{id, text}]`; `inputs.testPaths`; `inputs.assumptionsFile`.

**Task text for the agent:**
> Area `<area>`. Implement until the tagged tests of these rules pass: `<rules: one "- id – text" per line>`. **You must not modify test files** (`<testPaths>`, locked files) or the blueprint; the guard denies it. Follow `layers/tech`, the rule texts and the decisions they name. Never ask the user. If a rule leaves a point open, take the reading that follows the rule text most literally and append the assumption to `<assumptionsFile>` (inbox header (front matter with `source: implement`, `date`, `kind: note`, `areas`) if the file is new; entry: rule ID, open point, chosen reading, why). If you believe a test is wrong, say so in the assumptions file and in your result; do not edit the test.

**May read:** the project and the blueprint. **May write:** the project outside `testPaths`, locked test files and protected paths; `.amber/inbox/**` only inside `.amber/`.

**Gate (CLI):** all tagged tests of the rules in scope pass; no regression; locked test files unchanged (fingerprint). After `maxAttempts` failures the area is `blocked`, its rules stay `planned`, an inbox item explains why, and the run continues. Then the CLI promotes only rules with green tests (`rules promote`).

**Result format:** short result block (files changed, tests passing, assumptions written).
