# Configuration

Settings live in `.amber/amber.json`. You can edit it by hand. Unknown keys are kept when a script rewrites the file. Keys are written in a fixed order, with two-space indentation.

All paths and globs are relative to the project root, use forward slashes and the syntax `*` (within a segment), `**` (any segments), `?` and `{a,b}`. All commands are argument lists, never shell strings: `["python", "tests/run.py"]`, not `"python tests/run.py"`. This avoids quoting bugs.

## Every key of amber.json

| Key | Meaning |
|---|---|
| `formatVersion` | Integer. Used by `migrate` and every skill, script and hook. A blueprint with a higher number than the plugin supports makes every skill say "update the plugin", and every hook does nothing. |
| `projectVersion` | Last released version of your project (semantic versioning). `"0.0.0"` before the first release. Set by `release`. |
| `layers` | The layer IDs. Must match the folders under `layers/`. |
| `areaPaths` | Maps area IDs to globs of the source files that implement them, for example `"fees": ["src/fees/**"]`. Used by the Stop hook and `status`. Without an entry, a file belongs to the area when a path segment (folder or file name without extension) equals the area ID. |
| `testPaths` | Globs of all test files. Used by the test guard, fingerprints and the tag scan. |
| `testCommand` | The command that runs the tests, as an argument list. `null` if unknown. |
| `testReport` | `null`, or `{ "format": "junit", "path": "..." }`: where `testCommand` writes a JUnit XML report. With it, scripts know each test's result ("precise mode"). Without it, they know only whether the whole command succeeded ("coarse mode"). See [Test reports](#test-reports-junit-xml). |
| `testRuleTagPattern` | Python regular expression with a named group `rule`. Applied to test names and test files. Default: the rule ID in square brackets, `\[(?P<rule>[a-z][a-z0-9-]*-F?[0-9]+)\]`. For languages whose test names cannot contain brackets, use another pattern, for example `(?P<rule>[a-z][a-z0-9_]*_F?[0-9]+)__`; `_` in the captured ID is read as `-`. |
| `models` | Model alias per role: `extract`, `resolve`, `review`, `architect`, `judge`, `tests`, `implement`. Values: `haiku`, `sonnet`, `opus`, `fable`, `inherit`. See [Models and cost](#models-and-cost). |
| `architecture` | `maxVariants` (1-3), `areaSpread` (trigger T3), `weights` (criteria K2-K8, any non-negative integers), `tieMargin` (difference below which variants are tied, default 0.25). |
| `lintOnEdit` | `true` runs the linter after each edit. Set by the `linting` preset. |
| `lintRules` | List of `{ glob, format?, lint? }`. The first entry whose `glob` matches the edited file is used. `{file}` becomes the absolute path of the file. |
| `lintCheckCommand` | Optional command that lints the whole project. Used by `review` and rebuild phase 4. |
| `goldenCommand` | `null`, or the golden adapter as an argument list with `{case}` (the case folder) and `{actual}` (the file the adapter writes the actual output to). |
| `apiExportCommand` | `null`, or a command that prints the OpenAPI document of the software as JSON on stdout. Used by `api-diff`. |
| `presetSources` | Local directories with team presets. See [presets.md](presets.md). |
| `installedPresets` | Written by `presets` and `implement`. Makes installation idempotent. Per preset: `version`, `source`, `decision`, the chosen `languages`, and while the setup has not run `setupPending` (the commands) and `deferred` (settings such as `lintOnEdit` that wait for the setup). |
| `hooks` | Switches: `sessionStart`, `stopCheck`, `testGuard`. A missing key means `true`. |
| `extract` | `chunkTokens` (default 50000), `parallel` (default 4), `exclude` (globs). |
| `rebuild` | `maxAttempts` (default 3, also used by `implement`), `protectedPaths` (test runner configuration files that nobody may change during a rebuild). |
| `implement` | `reviewRounds` (0-5, default 2): rounds of the automatic review loop at the end of an `implement` run and of a rebuild; `0` switches it off (then rules that only a review can confirm stay `planned`). `testStrength`: optional check of the tests, off by default, see [below](#checking-the-strength-of-tests). |
| `resolve` | `confirmFeatures` (ask for a confirmation of every feature before its rules are written) and `requireReasons` (ask for the business reason when the source gives none). Both default to `false`. `wishCheck` (default `true`): before a wish leaves the inbox, every line must be covered and confirmed by a second agent. |
| `release` | `requireCoverage` (default `true`): a release stops while a requirement of a feature in it is not proven. See [Is everything I asked for built?](traceability.md#question-3-is-everything-i-asked-for-built-and-proven). |
| `inbox` | `requestJson` (default `false`): also keep the questions in `.amber/inbox/request.json`, where a front end can answer them. See [request.md](../integration/files/request.md). |
| `notifications` | List of targets that get the generated files on every change: SQS, Kinesis, Amazon MQ or REST, each with its own switch, document list and environment condition. Default: none. See [notifications.md](../integration/agentcore/notifications.md). |
| `counters` | Written by the CLI only. `question`: the highest question number ever used. |

The example's file is [examples/club-manager/.amber/amber.json](../../examples/club-manager/.amber/amber.json).

## Checking the strength of tests

A test can pass although it checks nothing useful. If you want to find such tests, switch this on in `.amber/amber.json`:

```json
"implement": {
  "testStrength": { "enabled": true, "mutations": 3, "maxMinutes": 5 }
}
```

After the review of an `implement` run, the plugin copies the project into a temporary folder and changes single lines there, for example `>=` to `<`. It uses the lines the reviewer named for a rule. If no test of the rule fails for any of the changes, the test is weak: the test writer adds a better test once, and the rule is checked again.

| Key | Meaning |
|---|---|
| `enabled` | `true` switches the check on. Default `false`. |
| `mutations` | How many changes are tried per rule at most, 1 to 10. Default 3. |
| `maxMinutes` | When the check stops, 1 to 9. Default 5. Rules it did not reach are named in the summary. |

- **It costs time.** Every try runs your whole test command once, and two more runs come first. With a test command of 20 seconds, about 13 tries fit into 5 minutes.
- **Your files are never changed.** Only the temporary copy is.
- **It needs tests that run in a copy.** Tests that use a fixed path or an installed version of your program do not notice the changes. The check detects this and says so.
- **It needs the review loop** (`reviewRounds` of 1 or more), because the reviewer names the lines.

## Who may change amber.json

Scripts and hooks run `testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand` and `apiExportCommand` as soon as they are set, sometimes without a separate prompt. Switched-on `notifications` are sent at once. There is no confirmation step.

**Whoever can change `.amber/amber.json` decides which commands run on your machine and where project data is sent.** So let only trusted people change it. On GitHub, name them in `.github/CODEOWNERS` and turn on "Require review from Code Owners" in the branch protection:

```
/.amber/amber.json @your-org/maintainers
```

- The review protects the main branch only. Before you check out somebody else's branch or pull request, read its change to `amber.json`.
- Before you open a foreign repository with the plugin, read its `amber.json`.

Older versions had the command `sdd-amber trust`. It is gone: remove it from your scripts. A leftover `.amber/.state/trust.json` has no effect and can be deleted.

## Permissions

Claude Code asks before it runs commands. Allow the plugin's command once:

```json
{ "permissions": { "allow": ["Bash(sdd-amber *)"] } }
```

Put it into `.claude/settings.json` (this project, shared), `.claude/settings.local.json` (this project, only you) or `~/.claude/settings.json` (all projects). The space before `*` matters.

Why a permanent rule? A skill can grant its own commands for the turn that invoked it. That grant ends when you send the next message. Multi-turn skills such as `resolve` and `rebuild` would ask again. A permanent rule avoids that.

For long runs see [workflow-rebuild.md](workflow-rebuild.md#permissions-for-a-long-run). Never allow git write commands. The plugin does not need them, and several hooks deny them.

If a permission for `sdd-amber` is refused, the skill says so and stops. It is an operator error, not something the skill works around.

## Install scope

```
claude plugin install sdd-amber@sdd-amber-marketplace                # user scope (default): all projects
claude plugin install sdd-amber@sdd-amber-marketplace --scope project  # shared in .claude/settings.json
claude plugin install sdd-amber@sdd-amber-marketplace --scope local    # only you, only this project
```

The hooks are registered for every session where the plugin is enabled, so every hook is a no-op unless a blueprint exists: no blueprint, silent exit, nothing else. A user-scope install therefore does not disturb your other projects. The blueprint is found by walking up from the current directory to the first `.amber/amber.json`.

For a rebuild, the plugin must also be enabled in the new project (automatic with a user-scope install).

## Hooks and their switches

The plugin registers four hooks. None calls a model or performs git writes. The network is used only when you switched on `notifications`; the guard never uses it.

| Hook | Does | Switch |
|---|---|---|
| SessionStart | Prints at most one line: open inbox items, planned rules, outdated format, a run in progress or paused. Deletes edit logs older than 7 days. | `hooks.sessionStart` |
| PreToolUse (the guard) | Denies writes to script-owned files, to locked tests, outside an agent's allowed paths, during a run, and reads of old code. Never allows anything the user's permissions deny. | `hooks.testGuard` (test lock only) |
| PostToolUse | Logs edited files for the Stop hook. Refreshes `inbox/status.json` after inbox edits. Runs the linter after an edit if `lintOnEdit` is `true`. | `lintOnEdit` |
| Stop | Asks Claude once to check the blueprint when code of an area was edited and its blueprint was not. Keeps a run going while it makes progress. | `hooks.stopCheck` |

Session line example:

```
sdd-amber: 3 open inbox items (2 unanswered questions) · 4 planned rules
```

The guard also protects script-owned files in every session: `.amber/audit/**`, every `decisions/index.md`, `.amber/.state/**`, `inbox/status.json`, `status.json`, `progress.json`. The reason in a denial names the command to use instead. `sdd-amber lock-tests on` locks all tests under `testPaths` by hand; `off` unlocks (refused during a rebuild).

Hooks never block a session on their own errors: no Python, a malformed `amber.json` or an internal error all mean "do nothing". Hook timings: without a blueprint a few hundred milliseconds on a laptop (the process start), a few hundred more with one. Slow machines or antivirus scans can double this. See [troubleshooting.md](troubleshooting.md#hooks-are-slow).

## Models and cost

Aliases are `haiku`, `sonnet`, `opus`, `fable` and `inherit` (the model of your session). Defaults:

| Key | Default | Why |
|---|---|---|
| `extract` | `haiku` | many chunks, simple reading |
| `resolve` | `sonnet` | judgment about meaning, moderate volume |
| `review` | `opus` | fresh eyes, ideally another model than the writer |
| `architect` | `opus` | design quality decides the outcome; runs rarely |
| `judge` | `sonnet` | structured scoring |
| `tests` | `sonnet` | tests from rules |
| `implement` | `sonnet` | code to pass the tests |

Cost thinking: save where volume is high (extract, tests, implement), spend where one decision is expensive to undo (architect, review). In a rebuild the models are chosen per phase in `rebuild.md`.

How Claude Code picks the model of a subagent, strongest first: the `model` parameter the skill passes (the alias from this table), then the agent's own setting, then the environment variable `CLAUDE_CODE_SUBAGENT_MODEL`, then the calling conversation. Two switches override the skills:

- `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` (together with `CLAUDE_CODE_SUBAGENT_MODEL`) forces one model for all subagents. The configured aliases then have no effect.
- The Claude Code setting `availableModels` restricts which models can be used. An alias that is not allowed fails.

On Amazon Bedrock, pin model versions. An unpinned alias resolves to Claude Code's built-in default for the platform.

## Test reports (JUnit XML)

A JUnit XML report lets scripts see every test result and match rule IDs in test names ("precise mode"). Without it, the plugin only knows pass or fail of the whole command ("coarse mode"): scripts scan the test files for rule tags and run the command. If it exits with 0, every rule with a tag counts as passed. Otherwise none does. A rebuild always uses precise mode. Set `testReport` to the file your test command writes.

| Framework | Command | Report |
|---|---|---|
| pytest | `["python", "-m", "pytest", "--junitxml=reports/junit.xml"]` | built in |
| unittest | a small runner script that writes JUnit XML (the example's `tests/run.py` does it) | stdlib has none |
| Jest | `["npx", "jest"]` with `jest-junit` installed (`npm i -D jest-junit`) and `"reporters": ["default", "jest-junit"]`; set `JEST_JUNIT_OUTPUT_FILE=reports/junit.xml` or configure `outputDirectory` | `jest-junit` |
| Go | `["gotestsum", "--junitfile", "reports/junit.xml", "--", "./..."]` | `gotestsum` |
| Rust, cargo-nextest | `["cargo", "nextest", "run"]` with `[profile.default.junit] path = "junit.xml"` in `.config/nextest.toml`; the file lands under `target/nextest/default/`, so set `testReport.path` to `target/nextest/default/junit.xml` | built in |
| Rust, cargo test | `cargo test -- -Z unstable-options --format json` piped through `cargo2junit` (needs a nightly toolchain and a wrapper script, because commands are not shell strings) | `cargo2junit` |
| JUnit, Maven | `["mvn", "test"]` | surefire writes `target/surefire-reports/TEST-*.xml`; point `path` to one file, or use a wrapper that merges |

Tests carry the rule ID in their names, for example `test_[fees-3]_half_fee_from_july`. Frameworks that do not allow brackets in names need a different `testRuleTagPattern` (see the table above).

## inbox/status.json: reading and answering from other software

`.amber/inbox/status.json` is generated (never edit it). Software that wants to know whether the inbox needs a person reads it, and answers questions with `sdd-amber inbox answer`. The document has `state`, `counts`, `nextAction` and `questions` (each with `id`, `title`, `select`, `options`, `suggested`, `answer`, `answerState`, `context`, `evidence`, `answerCommand`).

`state` is one of:

| State | Meaning | Exit code of `inbox status` |
|---|---|---|
| `empty` | The inbox is empty. | 0 |
| `idle` | Only skipped questions are left. | 0 |
| `needs-user` | At least one question is unanswered or invalid. | 10 |
| `needs-resolve` | No question waits, but answered questions or items exist: run `resolve`. | 11 |

Real output for the example:

```
$ sdd-amber inbox status
inbox: needs-user
questions: 2 unanswered, 1 answered, 0 invalid, 0 skipped
items: 1 unprocessed; requests.md: blank
next: Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve.
fees: request-2026-12-21-1.md (note, human)
Q1 [unanswered] Should a member be told when they move up from the waiting list? -> sdd-amber inbox answer Q1 --select <keys>
Q3 [unanswered] Which address parts should be stored separately? -> sdd-amber inbox answer Q3 --text <text>
```

A script that takes the suggested answer for every open question:

```python
import json
import subprocess

result = subprocess.run(["sdd-amber", "inbox", "status", "--json"], capture_output=True, text=True)
status = json.loads(result.stdout)          # exit code 10 means: questions wait for a person
for question in status["questions"]:
    if question["answerState"] != "unanswered":
        continue
    if question["select"] == "text":
        answer = ["--text", "street, number, postal code, city"]
    else:
        answer = ["--select", question["suggested"][0]]
    subprocess.run(["sdd-amber", "inbox", "answer", question["id"], *answer], check=True)
```

Answer forms of `inbox answer`: `--select a,c`, `--none`, `--text "..."`, `--other "..."`, `--skip`, `--drop`, `--clear`. Several questions can be answered in one call. After answering, the next step is `/sdd-amber:resolve`. For the full machine interface see the [integration documentation](../integration/index.md).

## cleanupPeriodDays

Claude Code deletes old session transcripts after `cleanupPeriodDays` days (default 30). `extract` reads your own past messages from those transcripts. If your project is older than the retention, the history is gone. Raise the value before you extract, in `~/.claude/settings.json`:

```json
{ "cleanupPeriodDays": 365 }
```

The plugin never edits that file for you.

## Minimum version and platforms

- Claude Code 2.1.353 or newer. The plugin manifest declares `engines` for it. The design was tested with that version. Older versions are not supported.
- Claude Code CLI, IDE extensions and the Agent SDK. Not claude.ai and not Cowork, because plugins with a `bin/` folder cannot be installed there.
- Python 3.9 or newer, standard library only.
- macOS, Linux, WSL, and Windows with Git Bash. The automated tests were run on Windows so far; see [testing.md](../developer/testing.md).
- Windows: Git Bash is required. Claude Code uses it for the Bash tool and for hooks when it is installed.
- Headless use (`claude -p "/sdd-amber:status"`) works. Never use `--bare`: it skips plugin hooks.
