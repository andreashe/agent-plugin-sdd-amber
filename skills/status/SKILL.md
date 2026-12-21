---
name: status
description: Shows where the sdd-amber blueprint stands - rules by status, missing tests, features, open inbox items, validation, trust and runs - by running the status command and printing its output unchanged.
when_to_use: When the user asks where things stand, what is left to do, or what the next step is. Also to check a single area (--area), the real test results (--run-tests), or machine-readable output (--json).
argument-hint: [--area <name>]
disable-model-invocation: false
allowed-tools: Bash(sdd-amber *)
---

# status — show where things stand

## The only job
Run **`sdd-amber status $ARGUMENTS`** and show its output **unchanged**. Nothing else: no further reading, no
interpretation, no additional commands, no summary of your own, no file reads, no fixes.

- Pass the user's arguments through as they are. The command accepts `--area <name>` (details for one area or layer),
  `--run-tests` (runs the trusted test command and lists rules whose tests fail), `--json` and `--write` (only
  rewrites `.amber/status.json`).
- Without `--area` the command prints only the summary table and the list of problems, to keep the output small.
- The skill works with an outdated blueprint format, so there is no `needs-migrate` stop. Run the preflight only if the
  command itself reports that it found no blueprint: then run `sdd-amber preflight --skill status --json` and say what
  it reports (no blueprint → `/sdd-amber:init`; `too-new` → the plugin must be updated).
- The output ends with the project's next action (`answer-questions`, `run-resolve`, `run-implement`, `resume-run`,
  `fix-blocked`, `run-migrate`, `update-plugin`, `trust-commands`, `fix-validation`, or none). Do not add to it.

## After the output
Only the machine-readable result, silently: `sdd-amber last-run --skill status --result ok --summary "status shown"`
(`--result blocked` when the command could not run). A refused permission to run `sdd-amber` is an operator error:
say so clearly (allow `Bash(sdd-amber *)`).

Never perform git write operations. Never change any file except what the command itself writes.
