# Skills reference

Every skill is started as `/sdd-amber:<name>`. All skills run the plugin's command `sdd-amber`, so allow `Bash(sdd-amber *)` once (see [configuration.md](configuration.md#permissions)). Every skill checks first that the blueprint exists, that its format is current and that Python is available. It suggests `init` when there is no blueprint and migrates an older blueprint by itself. No skill ever runs a git write command.

## Skills you start

| Skill | Started by | Model key |
|---|---|---|
| [init](#init) | you only | none |
| [presets](#presets) | you only | none |
| [extract](#extract) | you only | `models.extract` |
| [resolve](#resolve) | you, or Claude when the inbox has content | `models.resolve` |
| [implement](#implement) | you only | `models.tests`, `models.implement` |
| [status](#status) | you, or Claude | none |
| [rebuild-export](#rebuild-export) | you only | none |
| [rebuild-import](#rebuild-import) | you only | none |
| [rebuild](#rebuild) | you only | rebuild.md |

## Skills that run by themselves

You rarely type these. The last column says when it makes sense.

| Skill | Runs by itself | Start it by hand | Model key |
|---|---|---|---|
| [architect](#architect) | Claude or `resolve` starts it when a change is big enough (triggers T1-T5) | to compare architectures for a topic of your choice | `models.architect`, `models.judge` |
| [review](#review) | `implement` and `rebuild` contain their own review; Claude may start it after a larger feature | for the whole project, or after work done without `implement` | `models.review` |
| [release](#release) | at the end of a finished `implement` or `rebuild` run | to set the version yourself, or after work done in normal chat | none |
| [migrate](#migrate) | the upgrade itself runs at session start and at the start of every skill | only when a message tells you to | none |

Each skill ends by writing a small result file to `.amber/.state/last-run/<skill>.json`, which other software can read.

## init

- **Purpose:** create the blueprint of a project. Idempotent.
- **When:** at the start, or to repair a blueprint with missing standard files.
- **Prerequisites:** Python 3.9+. A project folder.
- **Reads:** project files (`detect` reads manifests and config, runs nothing).
- **Writes:** `.amber/` (rulebook, `amber.json`, `.gitignore`, `behavior/overview.md`, areas `data`, `api`, `integrations`, six layers, `inbox/requests.md`, the import folder `rebuild/import/`), reference blocks in `CLAUDE.md` and `AGENTS.md`.
- **Questions:** project description (free text), areas (numbered list), the detected test command, test paths and report path. Headless: `--answers <file>`.
- **Example:** `/sdd-amber:init a program for a sports club that manages members, fees and events`
- **Common mistakes:** confirming commands without reading them. Creating `.amber/` by hand. Running it in a subfolder: it finds the blueprint by walking up from the current directory, so run it at the project root.

## presets

- **Purpose:** install standard practices into layers.
- **When:** after `init`, or any time.
- **Prerequisites:** a blueprint.
- **Reads:** user, team and built-in presets.
- **Writes:** the layer `spec.md`, a decision "Adopted from preset", `installedPresets` in `amber.json`, optional files, `inbox/preset-<name>-conflict.md` on conflict.
- **Questions:** which presets (multi-select), a confirmation of the exact setup commands and file copies.
- **Example:** `/sdd-amber:presets linting`
- **Common mistakes:** expecting a preset to overwrite a layer you already filled. It writes a conflict question instead. See [presets.md](presets.md).

## extract

- **Purpose:** recover candidate rules from an existing project into the inbox.
- **When:** after `init`, for code written without sdd-amber. Re-run later for new or changed chunks.
- **Prerequisites:** a blueprint, areas confirmed.
- **Reads:** the repository in chunks (one extractor agent per chunk), optionally your own past messages from session history.
- **Writes:** `inbox/extract-plan.md`, `inbox/extract-<chunk>.md`, `.amber/.state/history/` (local). Never a `spec.md`.
- **Questions:** none. Session history is read only with `--history`; missing areas are created automatically.
- **Example:** `/sdd-amber:extract fees` or `/sdd-amber:extract --history` (also reads your past messages)
- **Common mistakes:** expecting specs right away: run `resolve` next. Running it with a huge repository and no `extract.exclude` for generated folders.

## resolve

- **Purpose:** process the inbox. Clarify features, apply answers, write rules, decisions and audit events.
- **When:** the inbox has notes, wishes, findings or answers. Also when `status` says `run-resolve` or `answer-questions`.
- **Prerequisites:** a blueprint. No `implement` or `rebuild` run in progress.
- **Reads:** the inbox, through resolver agents (one at a time). Specs and decisions of the affected areas.
- **Writes:** specs, `Rationale`, decisions, audit events, `questions.md`, archives processed files to `inbox/archive/<date>/`.
- **Questions:** usually none. Findings from `extract` are never asked about. When a second agent finds that a line of your wish is not covered and one correction does not help, it asks. Otherwise it asks only for facts or texts nobody but you can know, at most 25 per round, in `questions.md` and never in the conversation.
- **Example:** write a wish into `requests.md`, then `/sdd-amber:resolve`. If it wrote a question, answer it in `questions.md` and run it again.
- **Common mistakes:** editing the `Answer:` line of a question with a key that does not exist (the question becomes `invalid`). Expecting `resolve` to build code: it never does. Starting a rebuild with a non-empty inbox.
- **Check:** before a wish is archived, every line of it must be covered ([how](traceability.md#question-3-is-everything-i-asked-for-built-and-proven)). `resolve.wishCheck: false` switches this off.

Answer values: option keys (`b`, or `a, c` for many), text, `skip` (ask again later), `drop` (discard the items without a change), or `other` text.

## implement

- **Purpose:** build planned rules from start to finish without asking: red, green, promote, docs.
- **When:** after you wrote a wish, or after `resolve`. Without arguments it first runs `resolve` when a new wish or an answered question waits ([all cases](workflow-daily-development.md#waiting-wishes-resolve-runs-first)), and it resumes a paused, blocked or interrupted run.
- **Prerequisites:** `validate` passes, a test command (chosen by itself when missing), no unanswered question about a rule or feature you named (without such a selection these rules are left out), every rule in scope belongs to a ready feature, no rebuild running.
- **Reads:** the specs of the areas in scope.
- **Writes:** tests and code, `.amber/.lock-tests` entries during the run, `inbox/implement-assumption-<date>.md`, rule statuses (through `promote`), `progress.json`, `.amber/.state/implement-state.json`.
- **Questions:** none.
- **Example:** `/sdd-amber:implement --feature E00002`, `/sdd-amber:implement fees-7 fees-8`, `/sdd-amber:implement --area fees`
- **Common mistakes:** using it for a bug fix (ask Claude directly). Stopping the session and forgetting to resume: the session start line reminds you. Editing files by hand during a run: pause first with `sdd-amber implement pause`.

## status

- **Purpose:** show where things stand.
- **When:** any time.
- **Prerequisites:** a blueprint.
- **Reads:** the blueprint (by script). **Writes:** `.amber/status.json` (local).
- **Questions:** none.
- **Example:** `/sdd-amber:status`, `/sdd-amber:status --area fees`. Options: `--run-tests` runs the tests for real results, `--json` prints data.
- **Common mistakes:** reading "no test" as "broken". It means no tagged test exists for a rule that needs one.

## review

- **Purpose:** quality review of code and blueprint by a fresh agent, after the hard checks.
- **When:** after a larger feature, before a release. Not after every small change.
- **Prerequisites:** a blueprint.
- **Reads:** results of `validate`, `status --run-tests`, `api-diff`, `golden`, the lint command, and the code of the scope.
- **Writes:** `inbox/review-<date>.md` only. It never changes code or specs.
- **Questions:** none.
- **Example:** `/sdd-amber:review --area fees --model opus`
- **Common mistakes:** reviewing with the same model that wrote the code. Checks that could not run are reported as unverified, not as passed.

## architect

- **Purpose:** compare architecture variants and record the winner.
- **When:** Claude starts it on triggers T1-T5. You can start it with a topic, or continue an interrupted comparison.
- **Prerequisites:** a blueprint.
- **Reads:** the rules and decisions in scope (the designer), only the brief, variants and metrics (the judges).
- **Writes:** `layers/tech/comparisons/A<nnnnn>/`, a decision in `layers/tech`, an `architecture` audit event.
- **Questions:** none, ever. Open points go to the inbox.
- **Example:** `/sdd-amber:architect notifications for waiting-list changes`
- **Common mistakes:** starting it when you already know the solution. Record it as a decision with origin `user` instead. See [architecture-comparison.md](architecture-comparison.md).

## release

- **Purpose:** propose a version, write the changelog section, stamp the version.
- **When:** it runs at the end of a finished `implement` or `rebuild` run. Start it yourself when you ship work that was built in normal chat, or to choose the version.
- **Prerequisites:** a blueprint without validation errors. Every requirement of the features in this release is proven ([what that means](traceability.md#question-3-is-everything-i-asked-for-built-and-proven)).
- **Reads:** unreleased rules and decisions (`sdd-amber changelog --json`).
- **Writes:** `CHANGELOG.md` (Keep a Changelog, rule IDs in parentheses, grouped by feature), `Since` and `Version` values, `projectVersion` in `amber.json`. It never tags or commits and does not touch `package.json` unless you typed `--bump-files`.
- **Questions:** none. It takes the version you typed, otherwise its proposal (major when an API or integration rule was removed or replaced, minor for new rules, patch otherwise; below 1.0.0 breaking changes raise the minor version).
- **Example:** `/sdd-amber:release 1.3.0` or `/sdd-amber:release --bump-files`
- **Common mistakes:** expecting planned rules in the changelog. They are not part of a release. Building only half of a feature: the release then stops until the rest is built or you accept the gap.

## migrate

- **Purpose:** upgrade the blueprint format and the rulebook after a plugin update.
- **When:** rarely. The session start and the start check of every skill migrate by themselves. Use it when the session line still says "blueprint format outdated", or to see the details.
- **Prerequisites:** a blueprint that is older than the plugin supports. A newer blueprint needs a plugin update instead.
- **Writes:** copies `.amber/` to `.amber/.state/backup-<timestamp>/` first. Then changes files, refreshes the managed block of `.amber/README.md`. Ambiguous cases go to `inbox/migrate-<date>.md`.
- **Questions:** none. `sdd-amber migrate --dry-run` shows the plan.

## rebuild-export

- **Purpose:** collect everything a rebuild needs in one folder.
- **When:** in the old project, as the first step of a rebuild.
- **Prerequisites:** no run in progress. Damaged blueprint files are repaired on the way.
- **Writes:** `.amber/rebuild/export/` (not committed). An earlier export is replaced.
- **Questions:** none, unless a repair needs a decision about content.
- **Common mistakes:** editing files in the export folder. Change the project and export again.

## rebuild-import

- **Purpose:** prepare a new project for a rebuild from an export.
- **When:** in the new project, after `init` and after copying the export into `.amber/rebuild/import/`.
- **Reads:** the import folder.
- **Writes:** the blueprint of the new project, `.amber/rebuild.md`, `.amber/rebuild/import/choices.md`, imported inbox items.
- **Questions:** one: everything as it was, or what should change. A second one only when the project already has rules of its own (replace after a backup, or stop). Headless: `--answers <file>`.
- **Example:** answer `1 Node.js, 2 Fastify` to change the language and the framework.
- **Common mistakes:** running it in the old project (it refuses). Writing wishes about behavior into the answer: they belong in `.amber/inbox/requests.md`. See [workflow-rebuild.md](workflow-rebuild.md).

## rebuild

- **Purpose:** rebuild the software from the blueprint in a new project.
- **When:** in the new project after `rebuild-import`. Again to resume.
- **Prerequisites:** `.amber/rebuild.md` exists there (written by `rebuild-import`). Otherwise it names the steps to get there.
- **Reads:** also every file you added to `.amber/rebuild/import/`.
- **Writes:** the whole new project, plus `rebuild-state.json`, `rebuild-progress.md`, `rebuild-verdicts.json`, `.lock-tests`, the report in `inbox/`.
- **Questions:** none. It runs through to the finished software; it stops once after the architecture only with `pause-after-architect: yes`.
- **Common mistakes:** starting it in the old project. Using a permission mode that asks for every edit.
