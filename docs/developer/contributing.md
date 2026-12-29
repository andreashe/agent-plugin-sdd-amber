# Contributing

The plugin is built with itself. Its own blueprint is `.amber/` in the repository root; `CLAUDE.md` imports the rulebook. Contributing means following the same workflow the plugin teaches.

## Ground rules

1. **No git writes by Claude or any agent.** Never `add`, `commit`, `push`, `tag`, `stash`, `checkout`, `reset`, `clone`, `fetch`, `pull`. Read-only git (`status`, `diff`, `log`, `ls-files`) is fine. The maintainer commits.
2. **English everywhere:** code, comments, messages, docs.
3. **Python 3.9+, standard library only.** No installs. A third-party linter may only be a development tool with its settings in the repository; nothing may need it. No network outside `scripts/sdd_amber/notify/`.
4. **Never write into the plugin folder at runtime.** State goes into the project's `.amber/.state/`.
5. **Windows is a first-class platform.** Paths with spaces and non-ASCII characters, backslashes in hook input, Git Bash.

## Workflow (dogfooding)

```
1. read      .amber/behavior/overview.md -> pick the area -> read its spec.md
2. spec      new rule: row in spec.md, status planned (+ Rationale entry)
             changed behavior: old rule -> removed, new rule with new ID, decision links both
3. decision  sdd-amber decision new --area <area> --title "..." --rules <ids>
4. red       write the test, tag it with the rule ID in the first docstring line, see it fail
5. green     write the code
6. promote   sdd-amber rules promote <rule-ids>      (never edit "implemented" by hand)
7. docs      update docs/ where behavior or architecture changed
8. check     python tests/run.py ; sdd-amber validate ; sdd-amber index
```

Details:

- **Area map.** Which folders belong to which area is in `amber.json` → `areaPaths` (D00057): `scripts/sdd_amber/hooks/**` → `hooks`, `scripts/sdd_amber/rebuild/**` and `runs/**` → `rebuild`, `skills/<name>/**` → the skill's area, and so on. Edit code of an area → read and, if needed, update that area's spec. The Stop hook reminds you.
- **Rule IDs** are never reused or renumbered. A rule that no longer holds is struck through (`removed`) and stays in the table.
- **Decisions.** IDs come only from `sdd-amber decision new`. A record is required when alternatives existed, a rule is removed or replaced, a workaround is accepted (`shortcut`), or a preset is adopted. Never edit an old record except its `Status:` line (superseded) and, through `release`, its `Version:`. The numbering of this repository continues from the highest ID; list them with `sdd-amber decision show D000nn`.
- **Uncertain points** go to `.amber/inbox/` as a note, never silently into a spec. `/sdd-amber:resolve` processes them.
- **No behavior change** (refactoring, comments, tests only): change no rule and end the answer with `Blueprint unchanged: <reason>`.
- **Generated files** (`decisions/index.md`, `audit/index.*`, the README generated block) are never edited by hand: run `sdd-amber index`. `tests/test_own_blueprint.py` fails when they are stale.
- **Audit events** for features are created with `sdd-amber audit new`; the plugin's own baseline events are created at the end of the build.

## Size limits

Token economy is a requirement, checked by `tests/test_plugin_files.py`:

| File | Limit |
|---|---|
| `skills/*/SKILL.md` | under 200 lines (most important instructions first: only the start survives compaction) |
| `agents/*.md` | under 150 lines |
| rulebook `.amber/README.md` and its template | at most 150 lines |
| `spec.md` | warning above 300 lines: split the area |
| hook output | under 9,000 characters; the session line is one line |

Long reference material goes into files beside the skill (checklists, `phases/*.md`, `steps/*.md`, `rubric.md`) that the skill reads only when needed.

## Adding things

| To add | Do |
|---|---|
| A CLI command | register it in a `commands.py` (see [scripts.md](scripts.md)); `--json` output gets a schema in `templates/schemas/`; tests; mention it in the skill that uses it (`test_plugin_files.py` checks that every mentioned command exists) |
| A skill | `skills/<name>/SKILL.md` with frontmatter `name`, `description`, `when_to_use`, `allowed-tools: Bash(sdd-amber *)`, `disable-model-invocation` (`true` for skills only the user should start, e.g. `extract`); end with `sdd-amber last-run`; a `--answers` schema if it asks |
| An agent | see [agents.md](agents.md); update the guard policy C and its tests |
| A schema | `templates/schemas/<name>.schema.json` (subset: no `$ref` outside `$defs`, nullable as `anyOf`); add it to [docs/integration/schemas.md](../integration/schemas.md) |
| A hook behavior | change `hooks/`, keep "never exit 2", add a no-op test; update [hooks.md](hooks.md) |
| A preset | see [writing-presets.md](writing-presets.md) |
| A format change | raise `formatVersion`, add a migration step (`migrate/steps.py`), update [blueprint-format.md](blueprint-format.md), keep JSON views stable |

## Documentation

Docs are an output. They follow the plugin's own `docs` layer (`docs-split`): `docs/user/`, `docs/developer/`, plus `docs/integration/`, each with an `index.md` that lists every document with one line. Short sentences, Mermaid flowcharts for flows (plain text for folder trees and data layouts), concrete examples, no marketing language. Update the page whenever behavior changes; developer docs derive from `layers/tech` and the code, user docs from `behavior/`.

## Before you hand over

```
python tests/run.py -q > tests/reports/out.txt 2>&1   # all green
sdd-amber validate                                      # 0 errors
sdd-amber index                                         # nothing changes
claude plugin validate .                                # passes; one accepted warning: the root CLAUDE.md
```

Releasing is the maintainer's job: run `/sdd-amber:release`, set the same version in `.claude-plugin/plugin.json` (users receive updates only when it changes) and in `examples/agentcore/Dockerfile` (a test compares them), commit, set the exec bit once (`git update-index --chmod=+x bin/sdd-amber`).
