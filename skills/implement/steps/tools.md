# Step tools — install the preset tools and make the lint check pass

**Who acts:** `sdd-amber:amber-implementer` (model `models.implement`, given by `next`). Only present when an installed preset still has setup commands that never ran (for example the `linting` preset installed before the language was known, D00118).

**Inputs from `next`:** `inputs.setup` (`[{preset, description, command}]`, the setup commands to run, in order); `inputs.lintCheckCommand` (the command that lints the whole project, or `null`); `inputs.lintRules` (the format and lint commands used after every edit); `inputs.testPaths`.

**Task text for the agent:**
> Set up the project tools. Run these setup commands in the project folder, in this order: `<setup: one "- description: command" per line>`. A command that fails because of the project state (for example a missing module file) may be preceded by the minimal fix; never install anything globally. Then run the lint check `<lintCheckCommand>` and the formatter of `<lintRules>` over the whole project and fix every warning in the code (never in the tests `<testPaths>` or locked files, never the blueprint). All tests must stay green. Do not ask the user; if a tool cannot be installed, say exactly why in your result.

**May read:** the project and the blueprint. **May write:** non-test project files and the tool configuration files (guard policies C and D). `amber.json` is changed by the CLI only.

**Gate (CLI):** the lint check exits 0 (when there is one), implemented rules still pass, no previously passing test fails, locked tests unchanged. On success the CLI switches on the settings that waited for the setup (`lintOnEdit`). After the last failed attempt the step is skipped, the run goes on and the summary names the problem (`toolsProblem`); the settings stay off.

**Result format:** short result block (commands run with their outcome, warnings fixed).
