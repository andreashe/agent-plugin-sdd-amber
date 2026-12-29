---
name: release
description: Proposes the next semantic version from the blueprint, writes the CHANGELOG.md section (Keep a Changelog, rule IDs, grouped by feature) and stamps the version into the unreleased rules and decisions. Never tags or commits.
when_to_use: When the user types /sdd-amber:release to publish a version, optionally with the version as argument, and automatically at the end of a finished /sdd-amber:implement or /sdd-amber:rebuild run.
argument-hint: "[version] [--bump-files]"
disable-model-invocation: false
allowed-tools: Bash(sdd-amber *)
---

# release — version and changelog

## Rules (keep after compaction)
- The changes come from the blueprint (`sdd-amber changelog --json`), never from `CHANGELOG.md` and never from git history, except as suggestions for a patch release.
- Never create tags or commits, never run git write operations. Never change anything outside the project root.
- **No questions.** Never ask the user; choose the proposal and list the choices in the summary. Do not bump version numbers in project files (`package.json`, …) unless the user typed `--bump-files`.
- Rules still `planned` are not part of a release. If the changelog reports `blocked` (validation errors, or requirements of the released features that are not proven), stop and say so.
- **Never accept a gap yourself:** `--accept-open` and `release.requireCoverage` are decisions of the user. Never use or change them on your own.

## Steps
1. `sdd-amber preflight --skill release --json`: no blueprint → stop, point to `/sdd-amber:init`; `needs-migrate` → point to `/sdd-amber:migrate`; `too-new` → the plugin must be updated; rulebook import missing → read `.amber/README.md` first.
2. `sdd-amber phase step changelog`, then `sdd-amber changelog --json`. Use `blocked`/`blockedReason`, `projectVersion`, `firstRelease`, `proposed` (`bump`, `version`, `reasons`), `added`, `removed`, `decisions`, `features` (grouped added rules), `ungrouped`, `breaking`, `contractFiles`. `blocked: true` → stop. With `validationErrors` > 0 tell the user to fix `sdd-amber validate` first. Otherwise list `coverage.openRequirements` with their reasons and the ways on: `/sdd-amber:implement` for rules that are not built, a tagged test for a rule without one, `sdd-amber rules promote <rule> --reviewed --evidence <file:line>` after a look at a reviewed rule, or, as the user's own decision, `sdd-amber changelog --apply <version> --accept-open <requirement IDs>`.
   When the user started this skill directly (not at the end of an implement or rebuild run), also run `sdd-amber audit coverage --run-tests`: exit 1 → stop and list the gaps, exit 3 → say that the tests could not run and go on.
3. **Version.** If the skill argument is a version, take it. Otherwise take `proposed.version` and name its reasons in the summary. Rules:
   - **major**: a non-removed rule or fixed requirement in `api/` or `integrations/` was removed or replaced, or a contract file changed incompatibly (`breaking`, `contractFiles`);
   - **minor**: new rules became implemented;
   - **patch**: nothing is unreleased in the blueprint (pure fixes) → list what was fixed from the subjects of `git log` since the last release (read-only git) and the `fixed` answers. Directly after a finished `/sdd-amber:rebuild` the entry under Changed is that the software was rebuilt, with its technology. None available → stop and say that there is nothing to release;
   - below `1.0.0` breaking changes raise the minor version; the first release is `0.1.0`.
4. `sdd-amber phase step write`. **CHANGELOG.md** (project root; create with the standard Keep a Changelog header if missing). Add the section `## [<version>] - <date>` above the newest one, with the groups Added / Changed / Deprecated / Removed / Fixed / Security (only non-empty ones):
   - entries in user language from the rule texts, each ending with the rule IDs in parentheses, e.g. `Members can pause their membership (members-7).`;
   - rules of a feature event are grouped under the feature's title (`features[].title`); `ungrouped` rules go as plain entries;
   - `decisions` are classified by you from their text: Changed, Deprecated or Security; `removed` rules go to Removed; patch fixes to Fixed.
   The file is outside `.amber/` and is never a source.
5. `sdd-amber phase step stamp`, then `sdd-amber changelog --apply <version>`: stamps `unreleased` in the `Since` column and the decisions' `Version` line, regenerates the indexes, sets `projectVersion` in `amber.json`.
6. Project files with a version (`package.json`, `pyproject.toml`, …): change them only with `--bump-files` (or `bumpProjectFiles` true); otherwise name them in the summary.
7. `sdd-amber validate` once; report errors if any.

## Headless: `--answers <file>`
JSON per `templates/schemas/answers-release.schema.json`: `version`, `fixed` (patch: list of what was fixed), `bumpProjectFiles` (default false), `confirm`. The answers file is an optional input; the skill never asks. Take the arguments or the answers file, otherwise the proposal; say in the summary which defaults were used. `confirm: false` → write nothing and print the proposal only.

## End
Summary: version, number of entries per group, changed files (`CHANGELOG.md`, stamped rules and decisions, `amber.json`). Next step as a command the user types, e.g. "create the tag yourself: `git tag v<version>`" (the plugin does not). Last: `sdd-amber last-run --skill release --result <ok|blocked> --summary "<summary>" --changed CHANGELOG.md .amber/amber.json`.
