# Developer documentation

For people who extend, test or integrate the plugin's internals. Users read [docs/user/index.md](../user/index.md); systems that drive sdd-amber read [docs/integration/index.md](../integration/index.md).

| Document | What it answers |
|---|---|
| [architecture.md](architecture.md) | How the parts fit together: overview diagram, package map, principles, data flow, deviations from the original instructions with their decision IDs, and the verified platform facts. |
| [blueprint-format.md](blueprint-format.md) | The exact format of every `.amber/` file: specs, decisions, inbox, questions, audit events, golden cases, `rebuild.md`, `amber.json`; format versioning and `migrate`; the JSON schemas. |
| [hooks.md](hooks.md) | The four hooks: contract, fast path, timings, guard policies A-D and their limits, Stop hook logic, lint loop protection, Windows notes, exec bit. |
| [scripts.md](scripts.md) | The CLI: design, command registry and how to add a command, exit codes, JSON conventions, every command group, the run engine, rebuild and implement gates, architecture comparison. |
| [agents.md](agents.md) | The eight agents: tools, write areas enforced by the guard, inputs, result format, how models are chosen. |
| [writing-presets.md](writing-presets.md) | How to write a preset or a variant (`docs-simple`, `linting-strict`, `linting-relaxed`), where presets live, how to test one. |
| [testing.md](testing.md) | `tests/run.py`, JUnit and rule tags, fixtures and fake projects, running subsets, Windows tips, example project tests. |
| [contributing.md](contributing.md) | The workflow with the plugin's own blueprint, no git writes, `rules promote`, decisions, size limits, checklists. |

## Where to start

```
want to ...                                 read
------------------------------------------  ----------------------------
understand the whole thing                  architecture.md
add a CLI command                           scripts.md, then testing.md
change a file format                        blueprint-format.md, contributing.md
debug a hook or a denied write              hooks.md
write a team preset                         writing-presets.md
change an agent prompt                      agents.md
send a patch                                contributing.md
```
