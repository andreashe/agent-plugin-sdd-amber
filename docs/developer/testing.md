# Testing

The plugin's tests use Python's `unittest` and the standard library only. They need no network and no model: network targets are local stand-ins, and agents are played by the tests. Test paths contain spaces and non-ASCII characters on purpose.

## Run the tests

```
python tests/run.py                      # all tests, report in tests/reports/junit.xml
python tests/run.py guard                # only files matching *guard*.py
python tests/run.py test_hooks.py        # one file
python tests/run.py --report out.xml -q  # other report path, quiet
```

`tests/run.py` discovers `test_*.py`, runs them, prints failures with their traces, writes a JUnit XML report and exits 0 only when everything passed. A pattern without `*` or `.py` is wrapped as `*pattern*.py`.

**Where it was run:** Windows 10 with Git Bash and Python 3.12 (version 0.2.0). It was never run on Linux or macOS; these systems are supported by design. Whoever runs it there adds the system here.

The full suite takes several minutes (about 8-9 minutes on the development machine). Run subsets while you work; run everything before you finish.

Python on this project's Windows machine is `python` (also `py -3`); `python3` does not exist there. The launcher tries all three.

## JUnit report and rule tags

The plugin's own blueprint runs in **precise mode** (`amber.json` → `testReport` = `tests/reports/junit.xml`). The JUnit `name` of a test case is `<method name> <first docstring line>`. A rule tag at the start of the docstring therefore becomes part of the name that `testRuleTagPattern` reads:

```python
def test_session_line_lists_planned_rules(self):
    """[hooks-12] The SessionStart line names the number of planned rules."""
```

Convention:

- the first docstring line starts with one or more rule tags in brackets: `[hooks-12]`, `[api-27][api-28]`;
- a rule is `implemented` only when its tagged tests pass (`sdd-amber rules promote`);
- a test may carry several tags; several tests may carry the same tag;
- helper and infrastructure tests need no tag.

`tests/test_repository.py` checks the repository itself: manifest and version, folder layout, code style (unused imports, tabs, trailing blanks), JSON and shell syntax, line endings of the launchers, changelog format and documentation indexes.

Rules that only tell a model what to do have `Verify: review` instead of a test. Their proof is a named place: `sdd-amber rules promote <rule> --reviewed --evidence <file>:<line>`.

`tests/test_own_blueprint.py` checks the plugin's own blueprint (validates without errors, generated files are current).

## Test files

| File | Covers |
|---|---|
| `test_parsers.py`, `test_validate.py`, `test_decisions.py` | blueprint parsers, every error and warning of validate, decision IDs, indexes |
| `test_cli.py`, `test_machine.py`, `test_machine_interface.py` | dispatcher, exit codes, JSON, references, schemas, `get`, `export`, last-run, log |
| `test_inbox.py`, `test_audit.py` | answer grammar, numbering, status, requests; events, wording checks, status computation |
| `test_status.py`, `test_init.py`, `test_presets.py`, `test_builtin_presets.py` | status and nextAction, init/detect, preset install, shipped presets |
| `test_extract.py`, `test_release_migrate.py`, `test_checks.py` | inventory, history-extract, changelog, migrate, fingerprint, progress, api-diff, golden |
| `test_coverage.py` | line coverage of wishes, reviewer verdicts, evidence, `audit coverage`, release stop, test strength check |
| `test_arch.py` | variants, knock-out, metrics, scoring, tie-breaks, record |
| `test_runs.py`, `test_rebuild.py`, `test_rebuild_config.py`, `test_implement.py` | engine, rebuild state machine and gates, rebuild.md, implement |
| `test_hooks.py`, `test_guard.py` | launcher, four hooks, guard policies, Bash cases |
| `test_plugin_files.py` | frontmatter of skills and agents, size limits, no model names, every CLI command mentioned in a skill exists |
| `test_platform.py`, `test_run_py.py` | paths, globs, process execution, JUnit, the runner itself |
| `test_example_project.py` | the example project works with the plugin |
| `test_own_blueprint.py` | the plugin's own `.amber/` |

## Helpers and fixtures

- `tests/helpers.py`: `ProjectTestCase` gives every test a temporary project (`self.root`) under a path with spaces and umlauts; `make_blueprint()`, `set_spec()`, `rule()`, `write()`, `read()`, `run_cli(args, cwd)`.
- `tests/fixtures/`: transcript samples for `history-extract` (a mixed file with unknown records and secrets, a file in an unknown format).
- `tests/rebuild_fixture.py`: the **fake project** for rebuild and run-engine tests. A source project with areas `fees` and `members` (implemented and shortcut rules, a fixed requirement, a review rule) and a `tech` rule. `rebuild export`, a copy and `rebuild import` create the target. The tests play the agents: the "architect" sets test settings, the "skeleton" writes `runner.py` (a test command that turns `fake/results.json` into a JUnit report), the "test writer" writes tagged test files, the "implementer" flips cases to passed. No model is ever called.
- `tests/implement_fixture.py`: the same idea for `implement` (planned rules of one ready feature event, `runner.py`).
- `runs.clock.set_now()` replaces the clock so durations and estimates are deterministic.

Rule of thumb: **tests never call a model and never use the network.** Agents are played by test code that writes the files the real agent would write.

## Example project tests

`examples/club-manager/` has its own suite (`python tests/run.py` inside it, report `tests/reports/junit.xml`, 32 tagged tests). `tests/test_example_project.py` copies the example to a temporary folder, ignoring generated files (`.state`, `reports`, `status.json`, `progress.json`), then checks:

- `validate`: 0 errors, one intended warning;
- `status`, `inbox status` (exit code 10 `needs-user`), `audit status` (E00002 `partial`);
- `golden`, `rules promote` on the copy;
- JSON outputs against their schemas.

Always work on a copy: the commands create local files.

## Integration example tests

Every script under `examples/integration/` must run against a copy of `examples/club-manager` and produce the output the documentation shows (section 10 of the instructions). The test file for them is `tests/test_integration_examples.py`; it lives next to the example project test and uses the same copy helper. The AgentCore reference integration has its own offline tests in `docs/integration/agentcore/tests/test_agentcore.py` (no AWS, no model); they are part of the suite.

## Writing a new test

1. Pick the rule it verifies; put `[area-n]` first in the docstring.
2. Use `ProjectTestCase` and build the smallest blueprint that shows the behavior.
3. Test the unhappy paths: missing blueprint, too-new format, broken `amber.json`, Windows-style paths, paths with spaces.
4. For a hook: call it through the launcher once (never exit 2), and through `hooks.dispatch` for the logic.
5. For JSON output: validate with `machine.validator.validate_named(document, "<schema>")`.
6. Run the file, then `python tests/run.py test_own_blueprint`.

## Windows tips

- **Redirect the output to a file.** Piping the full run into `tail` or `head` can hang because of the subprocess tests. Use:

  ```
  python tests/run.py -q > tests/reports/out.txt 2>&1
  tail -n 30 tests/reports/out.txt
  ```

  In PowerShell: `python tests/run.py -q *> out.txt`.
- Run long suites in the background and look at the report file afterwards.
- Git Bash turns `/tmp/...` into a Windows path only for arguments; inside Python code use `tempfile` or `C:/...`.
- Paths in test data use forward slashes; the code under test must accept backslashes.
- Launcher tests need a POSIX `sh` (Git Bash) and are skipped without one (`no POSIX sh found`); the Windows-path tests run only on Windows.
- Antivirus scanners slow down the many small processes; exclude the temp folder if the suite takes much longer than expected.
- `__pycache__/` and `tests/reports/` are in the root `.gitignore`.

## Before you finish

```
python tests/run.py -q > tests/reports/out.txt 2>&1
sdd-amber validate            # own blueprint: 0 errors
claude plugin validate .      # one warning is accepted: the root CLAUDE.md
```
