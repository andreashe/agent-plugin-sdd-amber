# sdd-amber user documentation

This folder explains how to use sdd-amber. You do not need to know spec-driven development. Start with the first two documents, then pick the workflow that matches your project.

| Document | What it covers |
|---|---|
| [concepts.md](concepts.md) | The ideas: blueprint, what versus how, areas, layers, rules, decisions, inbox. |
| [phases.md](phases.md) | The lifecycle with diagrams, and which skill to run when. |
| [workflow-new-project.md](workflow-new-project.md) | How to start a project and the normal development cycle, from the empty folder to the first release. |
| [workflow-existing-project.md](workflow-existing-project.md) | Adopting sdd-amber in a project that already has code. |
| [extract-from-code-and-history.md](extract-from-code-and-history.md) | Recovering rules from code and from your past Claude Code sessions, in detail. |
| [workflow-daily-development.md](workflow-daily-development.md) | Wishes, `resolve`, `implement`, small changes, review, release. |
| [workflow-rebuild.md](workflow-rebuild.md) | Rebuilding the software in a new project: export, import, permissions, pause, resume, report. |
| [example-rebuild-go-to-nodejs.md](example-rebuild-go-to-nodejs.md) | Step-by-step example: a Go calculator is rebuilt with Node.js. |
| [presets.md](presets.md) | Built-in, personal and team presets; conflicts; the linting tools per language. |
| [architecture-comparison.md](architecture-comparison.md) | When and how architecture variants are compared and scored. |
| [traceability.md](traceability.md) | The audit trail: what was asked for, is it done, why this architecture. |
| [skills-reference.md](skills-reference.md) | Every skill: purpose, prerequisites, reads, writes, questions, example, mistakes. |
| [configuration.md](configuration.md) | Every `amber.json` key, models and cost, permissions, who may change it, hooks, test reports. |
| [choosing-models.md](choosing-models.md) | Selecting the model for each kind of work, in two scenarios: continuing the current project (`amber.json`) and a rebuild in a new project (`rebuild.md`). |
| [faq.md](faq.md) | Short answers to common questions. |
| [troubleshooting.md](troubleshooting.md) | Symptoms, causes and fixes. |

Other documentation: [developer documentation](../developer/index.md) and [integration documentation](../integration/index.md) (driving sdd-amber from another system).

Most examples use the project in [examples/club-manager](../../examples/club-manager/README.md): a small program for a sports club with members, yearly fees and events.
