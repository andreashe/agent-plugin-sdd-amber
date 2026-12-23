# sdd-amber

`sdd-amber` is a plugin for Claude Code for spec-driven development. When software is written with AI models, the code records only the *how*. The *what* and the *why* get lost: which problem is solved, which rules apply, which choices were deliberate and which were accidents. A stronger model that later rebuilds the software from the old code treats every flaw as intent. `sdd-amber` keeps the *what* and *why* in a plain-language folder, `.amber/` (the blueprint), next to the code. It keeps the blueprint up to date during normal development. It can later drive a full rebuild by another model, using the blueprint and behavior tests instead of the old code.

## Requirements

- Claude Code 2.1.353 or newer (CLI, IDE extensions or Agent SDK). claude.ai and Cowork are not supported, because the plugin ships a `bin/` launcher.
- Python 3.9 or newer on the `PATH` (`python3`, `python` or `py -3`). Standard library only, nothing to install.
- Windows: Git Bash (Git for Windows). Without it, the hooks do not run.
- Git, for read-only commands only. The plugin never commits, pushes or tags.

## Installation

Try it from a local checkout:

```
claude --plugin-dir /path/to/agent-plugin-sdd-amber
```

Install it through the marketplace in this repository:

```
claude plugin marketplace add /path/to/agent-plugin-sdd-amber      # or <owner>/<repo> on GitHub
claude plugin install sdd-amber@sdd-amber-marketplace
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
  G -- "next wish" --> C
```

```
/sdd-amber:init a small tool that manages the members and fees of a sports club
/sdd-amber:presets docs-split linting
# build features by asking Claude normally; write bigger wishes into .amber/inbox/requests.md
/sdd-amber:resolve
/sdd-amber:implement
```

## Quick start: existing project

```mermaid
flowchart LR
  A["init"] --> B["presets"] --> C["extract"] --> D["resolve"]
  D --> E{"questions?"}
  E -- "yes: answer questions.md" --> D
  E -- no --> F(["blueprint of the<br/>existing software"]) --> G["daily development"]
```

```
/sdd-amber:init
/sdd-amber:presets docs-split
/sdd-amber:extract
/sdd-amber:resolve     # answer .amber/inbox/questions.md, run it again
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
| `/sdd-amber:init` | Creates the `.amber/` blueprint, proposes areas, detects the test setup, records command trust. |
| `/sdd-amber:presets` | Installs standard practices (`docs-split`, `linting`, your own) into a layer. |
| `/sdd-amber:extract` | Recovers candidate rules from an existing project into the inbox. |
| `/sdd-amber:resolve` | Processes the inbox: wishes, findings and answers become rules, decisions and audit events. |
| `/sdd-amber:implement` | Builds planned rules from start to finish (tests red, code green) without questions. |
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
