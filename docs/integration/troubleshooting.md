# Troubleshooting

## A generated file looks old

`status.json`, `inbox/status.json` and `progress.json` are views that the plugin rewrites at certain moments (see [files.md](files.md)). A change made outside the plugin — a person adds a note to `.amber/inbox/` in an editor, edits `questions.md`, or changes a spec by hand — is not noticed until the next write. Rules of thumb:

- When you need certainty, **call the CLI**: `sdd-amber status --json`, `sdd-amber inbox status --json` (it also refreshes the file), `sdd-amber audit status --json`, `sdd-amber implement status --json` compute the same documents now.
- To refresh a file without reading it: `sdd-amber status --write`, `sdd-amber inbox status --write`, `sdd-amber index` (regenerates `audit/index.json` and the other generated files; `index --check` exits `1` when one is stale).
- Compare `generatedAt` / `updatedAt` with your clock. A `running` run whose `updatedAt` is much older than its longest step is *stalled*, see below.
- A file that never existed is not an error: `progress.json` appears with the first run, a last-run file with the first run of that skill.

## "not trusted": project commands do not run

The project commands in `amber.json` (`testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand`, `apiExportCommand`) run only when a person trusted their exact content. After a change the stored hash no longer matches:

```text
$ sdd-amber trust --check
Project commands in amber.json:
  testCommand: ["python", "tests/run.py"]
  …
not trusted
```

(exit `1`; with `--json`, `"trusted": false` and `"storedHash": null`). `status` then reports `nextAction.what = "trust-commands"` with the command `sdd-amber trust`, hooks skip the commands silently and skills stop with an explanation. **An integration does not run `sdd-amber trust` by itself:** the whole point is that a person reads the commands first. In a CI job that builds a throw-away checkout, run `sdd-amber trust` as an explicit step *after* the checkout was reviewed. Checks that depend on the commands (`golden`, `api-diff`, `status --run-tests`) end `unverified` (exit `3`) until then; an unverified result is never a pass.

## A run is paused and nothing happens

`nextAction.what` is `resume-run`, `runs[].state` is `paused`, and `progress.json` has `"state": "paused"` with a `reason`:

| `run.reason` | Meaning | Do |
|---|---|---|
| `paused by the user` | someone ran `pause`, or a rebuild's `pauseAfterArchitect` | review, then `sdd-amber implement resume` / `rebuild resume`, or start the skill again |
| `stopped without progress` | the session ended (the `Stop` hook paused the run; it does not pause while the current step's agent is still working and the run is not stalled) or the headless process was killed | start the skill again: `claude -p "/sdd-amber:implement"` (no arguments resumes) |

`sdd-amber implement status --json` (or `rebuild status`) prints the same document with `stalled`. A `running` run that does not update is *stalled* (no update for longer than the longest step plus 15 minutes): the process died without pausing. Resume it the same way: start the skill again without arguments (or run `resume`), and the run continues with the step that was running. If the cause was a denied permission (see `permission_denials` in the `claude` result, and the next section), fix that first. A `blocked` run (`fix-blocked`) used its attempts up; the `reason` and `progress.json` → `steps[].lastFailure` say what failed, and a person decides (fix the cause, then `resume`; `implement abort` ends a run and keeps all rules as they are).

## Permission prompts block unattended runs

`claude -p` has nobody to answer. A run that needs a permission it was not given either hangs (default mode) or fails fast (`dontAsk`). Symptoms: no output for a long time; `permission_denials` not empty in the JSON result; a skill summary saying a permission to run `sdd-amber` was refused. Fix:

1. Use `--permission-mode dontAsk` plus an allow list: `--allowedTools "Bash(sdd-amber *),Edit,Write,Read,Glob,Grep,Agent"` — and the test runner of the project (`Bash(python *)`, `Bash(npm test)`, …) for `implement` and `rebuild`.
2. Or put the same rules into the project's `.claude/settings.json` under `permissions.allow`.
3. Read `permission_denials` of the result to see which tool was refused, add that rule, resume.

Details and the other permission modes: [headless-skills.md](headless-skills.md).

## Headless invocation is not available

| Symptom | Cause | Fix |
|---|---|---|
| `claude: command not found` | Claude Code is not installed for the user running the integration | install it; `claude --version` must work (the plugin needs 2.1.353 or newer) |
| The prompt `/sdd-amber:resolve` is answered as plain text, "unknown skill" | the plugin is not installed for this project or was started with `--bare` | install the plugin (user scope) or add `--plugin-dir <plugin folder>`; never `--bare` (it skips plugin hooks and so the guard) |
| `is_error: true` with an authentication message | no credentials in the environment of the process | provide them as your platform does for non-interactive Claude Code (an API key or a logged-in session) |
| The run ends after about 10 minutes without a result | `-p` stopped waiting for background subagents | export `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, resume the run (it continues where it stopped) |
| `no blueprint found` (exit `2`, code `no-blueprint`) | the directory has no `.amber/amber.json` above it | run in the project directory or use `sdd-amber -C <dir>`; for a new project start with `/sdd-amber:init` |
| the skill stops saying a run is in progress | an `implement` or rebuild run owns the blueprint (`resolve` refuses to change it) | resume or abort the run first |
| `sdd-amber: command not found` | the plugin's `bin/` is not on the `PATH` of the process | call `<plugin>/bin/sdd-amber` (`.cmd` on Windows) or set `SDD_AMBER` in the examples |
| `no Python found` (exit `2`) | no Python 3.9+ on the `PATH` | install Python; the plugin needs only the standard library |

Without the model route a good deal still works: everything in [cli.md](cli.md) runs without `claude`, so a dashboard, a CI gate, `inbox add` and `inbox answer` keep working even where headless skills are not possible. The skills `resolve` and `implement` then run in a person's interactive session.

## Questions that never end

`needs-user` stays while a question is `unanswered` or `invalid` (an answer that does not match the options). `inbox status --json` lists them with `answerState`. Use `--skip` for questions that may stay open (they no longer count), or `--drop` for ones that are obsolete. `resolve` leaves skipped and unanswered questions in place and asks new ones only when it needs them.

## The CLI printed something that is not JSON

With `--json` every command prints exactly one JSON document, also when it fails (the error document, [cli.md](cli.md)). If the output is empty and the exit code is `2` with a Python traceback on standard error, the interpreter could not start the program: check `sdd-amber preflight --skill status --json` and the `PYTHONPATH`/`SDD_AMBER` of your process.

## Windows notes

Use `bin/sdd-amber.cmd`, and quote paths with spaces. The scripts in `examples/` set `SDD_AMBER` to a command that may hold several words (`python -m sdd_amber`); a path with spaces in it needs a small wrapper script. Paths inside the JSON documents always use forward slashes; `blueprint.root` and `blueprintRoot` of the live documents are absolute native paths.
