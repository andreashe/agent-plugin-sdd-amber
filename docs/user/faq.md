# FAQ

## Does sdd-amber commit my changes?

No. The plugin never runs `git commit`, `git push` or any other git write command. You commit. It reads git only with read-only commands (`status`, `diff`, `log`, `ls-files`). The guard hook denies git writes for the plugin's agents and during runs.

## What do I commit?

`.amber/` and your code. `.amber/.gitignore` already ignores `.state/`, `status.json`, `progress.json` and `inbox/status.json`.

## Is the blueprint a copy of my documentation?

No. Documentation, `CHANGELOG.md` and code are outputs. The blueprint is the source. It states what and why in testable rules, which documentation usually does not.

## Do I have to use the inbox for every change?

No. For small, clear changes ask Claude directly (path A). Use `requests.md` and `resolve` for larger features or when you want the questions settled before anything is built (path B). See [workflow-daily-development.md](workflow-daily-development.md).

## Why does `resolve` not build my feature?

By design. `resolve` clarifies, `implement` builds. This way all questions are asked in one place, and the build run needs none. To do both with one command, type `/sdd-amber:implement`: it [runs `resolve` first](workflow-daily-development.md#waiting-wishes-resolve-runs-first) when a wish waits.

## What if a rule is wrong?

Write the correction into `requests.md` or tell Claude. The old rule is struck through (`removed`), a new rule with a new ID replaces it, and a decision links both. IDs are never reused. Pure wording fixes can be edited in place.

## Can I edit `spec.md` by hand?

Yes, for rule texts, rationale and new `planned` rules. Do not change a status to `implemented` by hand: run `sdd-amber rules promote`. Do not edit generated files (`decisions/index.md`, `audit/**`, `status.json`). Run `sdd-amber validate` after hand edits.

## What is the difference between a decision and a rule?

A rule says what must be true ("A child pays 30 EUR per year"). A decision says why a choice was made and what else was considered ("Half fee from July, because monthly billing was too complicated"). Rules point to decisions.

## What is a shortcut?

A rule that describes a known compromise, for example "the billing address is one line of text" (members-6 in the example). It is built, but a rebuild may improve it. A rebuild keeps shortcuts unless their layer is decided again. To remove one, write the wish into `requests.md`.

## Can I change the programming language of a project?

Yes, with a rebuild. Export the blueprint, import it into a new project and choose "Programming language" as the thing that changes. The rules stay, the code is written again. See [example-rebuild-go-to-nodejs.md](example-rebuild-go-to-nodejs.md).

## Do I have to do something after a plugin update?

No. An older blueprint is migrated by itself at the next session start or skill, after a backup.

## Do tests have to carry rule IDs?

For rules with `Verify: test`, yes: that is how a rule becomes `implemented`. Put the ID in square brackets in the test name, for example `[fees-3] half fee from July`. Other tags are possible through `testRuleTagPattern`.

## Does it work without a JUnit report?

Yes, in coarse mode: all tagged rules pass or fail together with the whole test command. Configure a report for precise results. See [configuration.md](configuration.md#test-reports-junit-xml).

## Does it work in claude.ai or Cowork?

No. The plugin needs the `bin/` launcher and hooks, which are only available in Claude Code (CLI, IDE extensions, Agent SDK).

## Which Python do I need?

3.9 or newer on the `PATH`, as `python3`, `python` or `py -3` (the launcher tries them in this order). No packages to install.

## How much does it cost?

Per skill, you choose the model. Extract is the biggest volume (cheap model). Architecture comparisons use a strong model once and a mid-tier model twice, and read no code. A rebuild is the biggest job. See [configuration.md](configuration.md#models-and-cost).

## Are my session transcripts sent anywhere?

`extract` reads your own past messages locally, masks credentials, and writes them to `.amber/.state/history/` (local, ignored by git). Only derived findings are written to the inbox. The messages are processed by the model you choose for `extract`, like any other file Claude reads. Say no or use `--no-history` to skip.

## Can another system drive sdd-amber?

Yes. See the [integration documentation](../integration/index.md).

## Can I rebuild in the same folder?

No. The rebuild runs in a new project, in its own session. The old code stays untouched. See [workflow-rebuild.md](workflow-rebuild.md).

## How do I get rid of the plugin?

Disable or uninstall it in Claude Code. `.amber/` is plain Markdown and JSON. It stays useful without the plugin, and you can delete it any time.
