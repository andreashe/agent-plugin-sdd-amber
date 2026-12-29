# sdd-amber

**Build with any AI model today. Rebuild with a better one tomorrow, on any tech stack, without losing a single business requirement.**

- **Rebuild with a better model or a new stack.** Switch models, languages or frameworks; your business rules and their reasons carry over intact.
- **Your intent outlives your code.** Rules, reasons and decisions live in plain language, separate from the implementation.
- **Works on existing projects.** Recovers rules and their background from your code, comments and history.
- **Proven by tests.** Every rule has a behavior test; a feature is done only when its tests pass.
- **Fully traceable.** See what was requested, why, how it was built, and why one architecture beat the alternatives.
- **Hands-off building.** Questions are settled up front; features then build from start to finish without interruptions.
- **Maintains itself.** The blueprint stays current during normal development, with no extra documentation work.
- **Ready for automation.** Every step can be read and controlled as JSON, from dashboards, CI pipelines or agents.

## What it is

`sdd-amber` is a Claude Code plugin for spec-driven development. Code written with AI records only the *how*; the *what* and *why* get lost, and a later model treats every flaw as intent. `sdd-amber` keeps them in a plain-language blueprint, `.amber/`, next to the code, keeps it current as you work, and can later drive a full rebuild by another model or on another stack, based on the blueprint and behavior tests instead of the old code.

## Requirements

- Claude Code 2.1.353 or newer (CLI, IDE extensions or Agent SDK). claude.ai and Cowork are not supported, because the plugin ships a `bin/` launcher.
- Python 3.9 or newer on the `PATH` (`python3`, `python` or `py -3`). Standard library only, nothing to install.
- Windows: Git Bash (Git for Windows). Without it, the hooks do not run.
- Git, for read-only commands only. The plugin never commits, pushes or tags.

## Installation

Install it through the marketplace in this repository:

```
claude plugin marketplace add andreashe/agent-plugin-sdd-amber
claude plugin install sdd-amber@sdd-amber-marketplace
```


Try it from a local checkout:

```
claude --plugin-dir /path/to/agent-plugin-sdd-amber
```



Allow the plugin's command once, so skills and hooks run without a prompt each time. In `.claude/settings.json` (project) or `~/.claude/settings.json` (user):

```json
{ "permissions": { "allow": ["Bash(sdd-amber *)"] } }
```

## Quick start: new project

```mermaid
flowchart LR
  A["init"] --> B["presets"] --> C["write wishes into<br/>requests.md"] --> D["resolve"]
  D --> E{"questions?"}
  E -- "yes: answer questions.md" --> D
  E -- no --> F["implement"] --> G(["software, version<br/>and changelog"])
  C -- "quick way: implement<br/>runs resolve itself" --> F
  G -- "next wish" --> C
```

```
/sdd-amber:init a small tool that manages the members and fees of a sports club
/sdd-amber:presets docs-split linting
# write your wishes into .amber/inbox/requests.md, then:
/sdd-amber:implement
```

**The quick way:** `implement` alone is enough. It turns waiting wishes into rules (`resolve`) and then builds them. If it needs an answer from you, it says so and builds the rest.

**The careful way:** run `resolve` first, read the new rules in `.amber/behavior/`, then build:

```
/sdd-amber:resolve
/sdd-amber:implement
```

Small, clear changes need neither: ask Claude normally. All cases: [what implement does with waiting wishes](docs/user/workflow-daily-development.md#waiting-wishes-resolve-runs-first).

## Quick start: existing project

```mermaid
flowchart LR
  A["init"] --> B["presets"] --> C["extract"] --> D["resolve"] --> F(["blueprint of the<br/>existing software"]) --> G["daily development"]
```

```
/sdd-amber:init
/sdd-amber:presets docs-split
/sdd-amber:extract
/sdd-amber:resolve     # decides the findings by itself, no questions
```

## Quick start: rebuild with another technology

```mermaid
flowchart LR
  subgraph OLD["Old project"]
    A["rebuild-export"]
  end
  subgraph NEW["New, empty project"]
    B["init"] --> C["copy the export<br/>into import"] --> D["rebuild-import<br/>(one question)"] --> E["rebuild"] --> F(["software, version<br/>and changelog"])
  end
  A -- "export folder" --> C
```

```
# old project
/sdd-amber:rebuild-export
# new, empty project
/sdd-amber:init
# copy the content of <old project>/.amber/rebuild/export/ into .amber/rebuild/import/
/sdd-amber:rebuild-import      # "everything as it was" or e.g. "1 Node.js"
/sdd-amber:rebuild
```

Step by step: [docs/user/example-rebuild-go-to-nodejs.md](docs/user/example-rebuild-go-to-nodejs.md).

## Skills

| Skill | What it does |
|---|---|
| `/sdd-amber:init` | Creates the `.amber/` blueprint, proposes areas, detects the test setup. |
| `/sdd-amber:presets` | Installs standard practices (`docs-split`, `linting`, your own) into a layer. |
| `/sdd-amber:extract` | Recovers candidate rules from an existing project into the inbox. |
| `/sdd-amber:resolve` | Processes the inbox: wishes, findings and answers become rules, decisions and audit events. |
| `/sdd-amber:implement` | Processes waiting wishes, then builds planned rules from start to finish (tests red, code green) without asking. |
| `/sdd-amber:status` | Shows where things stand: rules, tests, features, inbox, runs. |
| `/sdd-amber:rebuild-export` | Old project: collects everything a rebuild needs in one folder. |
| `/sdd-amber:rebuild-import` | New project: takes the export in, asks once what should change, prepares the rebuild. |
| `/sdd-amber:rebuild` | Rebuilds the software from the blueprint in the new project. |

Architecture comparison, review, version and changelog, and format upgrades run by themselves where they are needed. Starting them by hand is possible but rarely necessary: see the [skills reference](docs/user/skills-reference.md#skills-that-run-by-themselves).

## Documentation

- [docs/user/index.md](docs/user/index.md): how to use sdd-amber, step by step.
- [docs/developer/index.md](docs/developer/index.md): architecture, file formats, hooks, agents, tests, extending.
- [docs/integration/index.md](docs/integration/index.md): driving sdd-amber from another system.

A complete example project with a real blueprint is in [examples/club-manager](examples/club-manager/README.md).

## License

MIT, see [LICENSE](LICENSE).
