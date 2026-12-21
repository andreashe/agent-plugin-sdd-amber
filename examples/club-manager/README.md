# Club Manager (example project)

A tiny Python program for a sports club (members, yearly fees, events) together with a **complete `.amber/` blueprint**.
It is the worked example of the `sdd-amber` plugin: the documentation, the example scripts and the plugin's tests use it.
The code is deliberately small; the interesting part is the blueprint.

## What the example shows

| Where | What |
|---|---|
| `.amber/behavior/overview.md` | The areas `members`, `fees`, `events`, `data`, `api`, `integrations` with keywords for routing. |
| `.amber/behavior/*/spec.md` | Rules in every status: `implemented`, `planned` (fees-7, fees-8, events-5), `shortcut` (members-6) and `removed` (fees-4, members-5); `Verify: test` and `Verify: review`; `Rationale` entries with the basis `stated`, `derived` and `not stated`. |
| `fees-F1` | A fixed requirement: the bank export format XYZ, with `attachments/bank-xyz.md` and the golden case `behavior/fees/examples/bank-export-basic/`. |
| `.amber/*/decisions/` | 13 decisions, `Origin: user` and `ai`; D00001 is superseded by D00003 (half fee from July); D00004 is a `shortcut`. |
| `.amber/layers/` | The six layers `design`, `tech`, `copy`, `operations`, `docs`, `linting` with rules. |
| `.amber/audit/` | A baseline event (E00001) and the feature "Family discount" (E00002), which is only `partial`: the rules `fees-7` and `fees-8` are still planned. |
| `.amber/inbox/` | One open question set (`questions.md`: a `one`, a `many` and a `text` question, one of them answered), one human note, and the empty `requests.md` template. `inbox status` therefore reports `needs-user`. |
| `src/`, `tests/` | One package per area, tests tagged with the rule ID in brackets (`[fees-3]` in the first docstring line). |

Choices: the project has no REST interface, so `api` describes the command line and the export file, there is no
`openapi.json`, `apiExportCommand` is `null`, and `api-diff` reports nothing to compare.

## Run the program

```
python src/club.py member add --name "Anna Berg" --birth-year 1985 --address "Lindenweg 4" --joined 2020-03-01 --iban DE02120300000000202051
python src/club.py fees --year 2026
python src/club.py export-bank --year 2026 --out export.xml
python src/club.py event add "Summer party" 2026-07-18 --capacity 20
```

The data is stored in `club-data.json` in the current folder; set `CLUB_DATA` to use another file.

## Run its tests

```
python tests/run.py
```

This runs the unittest suite and writes the JUnit report `tests/reports/junit.xml`, which `amber.json` names as `testReport`.
The test names carry the rule IDs, so `sdd-amber rules promote` knows which rules are verified.

## Try the plugin on it

**Work on a copy.** The commands below create local files (`.amber/.state/`, `status.json`, test reports) that are not meant to stay in this folder. Copy it first:

```
cp -r examples/club-manager /tmp/club-manager && cd /tmp/club-manager
sdd-amber trust                 # review and store the trust hash of the test and golden commands
sdd-amber validate              # 0 errors, 1 warning: events-5 is mentioned by no audit event
sdd-amber status                # areas, features (family discount: partial), inbox
sdd-amber golden                # pass: bank-export-basic
sdd-amber inbox status          # needs-user, exit code 10
sdd-amber audit status          # E00002 Family discount [partial]
sdd-amber rules promote --all-planned    # promotes nothing: the planned rules have no tests yet
```

With Claude Code, start in the copy with `claude --plugin-dir <path to the plugin>` and try `/sdd-amber:status`, then answer the questions in `.amber/inbox/questions.md` and run `/sdd-amber:resolve`, or ask Claude to build the planned family discount (`/sdd-amber:implement`).

The plugin's own test `tests/test_example_project.py` does all of this against a temporary copy.
