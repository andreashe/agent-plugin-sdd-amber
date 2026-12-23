# Troubleshooting

Each entry has a symptom, a cause and a fix. Run `/sdd-amber:status` or `sdd-amber preflight --json` first when you are not sure what is wrong.

## The Stop hook keeps nagging during a refactoring

**Symptom:** After code edits, Claude is asked "You changed code in `fees` but not the blueprint".

**Cause:** The Stop hook saw edits of source files of an area and no blueprint change in that turn.

**Fix:**
- If behavior did not change, Claude should end its answer with `Blueprint unchanged: <reason>`. Ask it to do so.
- Tests, docs and files outside any area never trigger the reminder. If your files do, check `areaPaths` in `amber.json`: without entries, a file belongs to an area when one of its path segments equals the area ID.
- The reminder comes at most once per turn (outside a run).
- For a long refactoring session, turn the check off: `"hooks": { "stopCheck": false }` in `amber.json`. Turn it on again afterwards.

## Extract finds too much

**Symptom:** Hundreds of findings, many about generated or vendored code.

**Cause:** The inventory includes every file that git tracks (or all files if the project is not a git repository).

**Fix:**
- Add globs to `extract.exclude` in `amber.json` (`"extract": { "exclude": ["generated/**", "docs/**"] }`), delete `inbox/extract-plan.md`, and run `/sdd-amber:extract` again. Done chunks with an unchanged hash are kept.
- Run it per area: `/sdd-amber:extract fees`.
- Lock files, `node_modules`, `vendor`, `dist`, `build`, `target`, `.venv`, binaries and files over 1 MB are always excluded.
- `resolve` decides the findings without asking. Remove a rule you do not want through a note in `requests.md`.

## A test was changed during rebuild

**Symptom:** The report or the gate says a fingerprint changed, or a test file is locked.

**Cause:** During a rebuild, test files are locked after the red step. The guard denies writes to them, and a hash check at each gate catches anything the guard cannot see (for example a shell command). A change is treated as an alarm.

**Fix:**
- If the implementer thought a test was wrong, it wrote `inbox/rebuild-test-doubt-<area>.md`. Read it. If the test is wrong, the rule was probably unclear: fix the rule through the inbox and `resolve`.
- Do not edit locked tests during a run. A test changed behind the guard's back (for example through a shell command) fails the fingerprint check at the next gate, and the report shows an alarm. Revert the change and let the run continue.
- Outside a rebuild, `sdd-amber lock-tests off` removes a manual lock.

## Hooks do nothing on Windows

**Symptom:** No session line, no guard, no Stop check.

**Cause:** Claude Code runs plugin hooks with Git Bash. Without it, a hook may run in PowerShell, where the command form fails and is ignored without a message.

**Fix:**
1. Install Git for Windows (it includes Git Bash). Restart Claude Code.
2. Check that `bash --version` works in a terminal.
3. Check that Python works: see the next entry.
4. Use `claude --plugin-dir` once to confirm the plugin loads, and run `/reload-plugins`.
5. During a rebuild, the setup step tests the guard with a canary write. If hooks are inactive, the run stops with an explanation. `implement` does not do this.

## Python not found

**Symptom:** `sdd-amber needs Python 3.9 or newer on PATH`, or skills stop at preflight.

**Cause:** The launcher tries `python3`, then `python`, then `py -3`, and takes the first that reports 3.9 or newer. On Windows, `python3` is often a stub that opens the Microsoft Store, and it does not report a version.

**Fix:**
- Install Python 3.9 or newer. On Windows, tick "Add python.exe to PATH" in the installer, or install the Python Launcher so that `py -3` works.
- Check from the same terminal that starts Claude Code: `python3 --version`, `python --version`, `py -3 --version`.
- Restart Claude Code after changing the `PATH`.
- Hooks stay silent without Python (the session start hook prints one line saying so). Skills stop with a clear message.

## Commands not trusted

**Symptom:** The session line says `project commands not trusted, run "sdd-amber trust"`. Skills stop. Lint on edit does nothing.

**Cause:** `testCommand`, `lintRules`, `lintCheckCommand`, `goldenCommand` or `apiExportCommand` changed since you last trusted them. A pull, a preset or your own edit can do this.

**Fix:** Read the commands that `sdd-amber trust` prints. If they are what you expect, the same command stores the hash. If a command came from somewhere you do not know, do not trust it. See [configuration.md](configuration.md#command-trust).

## "This project is not prepared for a rebuild"

**Symptom:** `/sdd-amber:rebuild` stops at once.

**Cause:** `.amber/rebuild.md` is missing. Either this is the old project, or the import has not run yet.

**Fix:** In the old project run `/sdd-amber:rebuild-export`. Copy the content of its `.amber/rebuild/export/` into `.amber/rebuild/import/` of the new project. Run `/sdd-amber:rebuild-import` there, then `/sdd-amber:rebuild`. Nothing was changed by the failed start.

## The import refuses to run

| Message | What to do |
|---|---|
| there is no export in `.amber/rebuild/import` | Copy the **content** of the export folder, so that `manifest.json` lies directly in `import/` (or in one folder inside it). |
| there is more than one export | Keep only one of the named folders. |
| the export is damaged | Export again in the old project and copy all of it. |
| written by a newer plugin | Update the plugin on this computer. |
| this is the project the export came from | You are in the old project. Create a new folder for the rebuild. |
| this project already has a blueprint with content | The import can replace it after a backup; the skill asks you. |
| this project has a rebuild run | Finish it, then `sdd-amber rebuild clean`. |

A refused import has changed nothing.

## The rebuild is blocked

**Symptom:** The orchestrator says `blocked` and names a step.

**Cause:** A step failed `rebuild.maxAttempts` times (default 3).

**Fix:**
1. Run `sdd-amber rebuild status` and read the last gate failure. Read the inbox item the CLI wrote.
2. Typical causes: a test that conflicts with a rule (`rebuild-test-doubt-*.md`), a missing tool (the test runner cannot start), a golden case without an adapter, hooks not active (guard canary).
3. Fix the cause. If a rule was unclear, write the correction into the inbox and run `/sdd-amber:resolve` in the new project.
4. Run `/sdd-amber:rebuild` again. It resumes at the blocked step with the counter reset.
5. A blocked code-green step does not stop the run. That area's rules stay `planned`. Check the final report for them.

See [workflow-rebuild.md](workflow-rebuild.md#blocked).

## The rebuild ended, but there is no software

**Symptom:** `.amber/layers/tech/` is filled and the inbox has `architect-…` notes, but there is no source code.

**Cause:** The run is paused, not finished. `sdd-amber rebuild status` says `rebuild paused` and why. With `pause-after-architect: yes` in `.amber/rebuild.md` it stops after the design; earlier versions set this by themselves when the technology changed.

**Fix:** Start `/sdd-amber:rebuild` again. It continues with the skeleton, tests and code.

## An implement run is paused or stopped

**Symptom:** The session line says `implement paused`.

**Fix:** Type `/sdd-amber:implement` without arguments. It resumes from `.amber/.state/implement-state.json`. Use `sdd-amber implement status` to see the state and `sdd-amber implement abort` to end the run without changing rule statuses.

## "A run is in progress" blocks my edits

**Symptom:** The guard denies a write with "During a run only the agent named by `sdd-amber <rebuild|implement> next` writes files."

**Cause:** A run has status `running`. Only the named agent may write, and you may write into `.amber/inbox/`.

**Fix:** Pause the run (`sdd-amber implement pause` or `sdd-amber rebuild pause`), edit, resume.

## The blueprint format is outdated or too new

**Symptom:** `blueprint format outdated, run /sdd-amber:migrate`, or "update the plugin".

**Cause:** An older blueprint is normally migrated by itself. The message means that this was not possible, for example because a migration step failed. Nothing was changed.

**Fix:** Outdated: run `/sdd-amber:migrate`; it shows the reason. After a migration the backup is in `.amber/.state/backup-<timestamp>/`. Too new: the blueprint was written by a newer plugin. Update the plugin.

## Hooks are slow

**Symptom:** A noticeable delay before every tool call.

**Cause:** Every hook starts a process. On slow machines, with antivirus scanning, or on a network drive, that takes longer than on a laptop with an SSD. Typical times on a developer laptop are well under a second per hook. The guard has fast exits for tools it has nothing to say about.

**Fix:**
- Exclude the plugin folder and your project from real-time virus scanning.
- Keep the plugin on a local disk.
- Switch off what you do not need: `hooks.sessionStart`, `hooks.stopCheck`, `lintOnEdit`. The guard cannot be switched off, except the test lock with `hooks.testGuard`.
- Hook timeouts are upper limits of 10 seconds (150 for the lint hook), not targets. A hook that times out is ignored and never breaks a session.

## `sdd-amber: command not found` or permission denied

**Symptom:** The Bash tool cannot find `sdd-amber`, or says permission denied.

**Cause:**
- The plugin is not enabled in this session, so its `bin/` is not on the `PATH`.
- On macOS or Linux, the launcher `bin/sdd-amber` lost its executable bit (a copy through a zip file or a Windows drive does that).
- The permission rule `Bash(sdd-amber *)` is missing or the call was denied.

**Fix:** Run `/reload-plugins` or restart with `--plugin-dir`. Set the executable bit: `chmod +x <plugin>/bin/sdd-amber`. Check your permissions (see [configuration.md](configuration.md#permissions)). On Windows the `.cmd` launcher is used by other tools, and Git Bash finds the extensionless script.

## Questions are marked invalid

**Symptom:** `inbox status` shows `invalid`.

**Cause:** The `Answer:` line has a key that is not an option, an empty value, or more than one key for a `Select: one` question.

**Fix:** Correct the line. The status output names the problem. Or answer with `sdd-amber inbox answer Q1 --select b`, which checks the key for you.

## Validation errors

`sdd-amber validate` lists errors with the file. Common ones: a rule ID that appears twice, a decision ID that does not exist, a requirement without a rule, a generated file edited by hand (`sdd-amber index` regenerates it). Warnings do not fail validation. "Rule without origin" means no audit event mentions that rule: the example project shows one on purpose.
