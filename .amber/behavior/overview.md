# sdd-amber

## What and why
The plugin `sdd-amber` keeps the what and the why of a software project in a folder named `.amber/`, separate from the code and in plain language, and keeps that record up to date during normal development. It can later drive a full rebuild of the software by a different, usually stronger, model from the blueprint and behavior tests instead of from the old code. It serves developers who build software with AI models and who want decisions, rules and mandates to survive the next rebuild.

## Areas
| Area | Description | Keywords |
|---|---|---|
| init | Sets up the blueprint in a project, the reference blocks and the project settings. | init, setup, new project, CLAUDE.md, AGENTS.md, requests.md, detect, repair |
| presets | Lists and installs standard practices (presets) into empty layers. | preset, docs-split, linting, layer, install, variant, team preset, conflict |
| extract | Recovers candidate rules from an existing project, session history and code, into the inbox. | extract, existing project, inventory, chunk, history, findings, intended, suspicious |
| resolve | Processes the inbox: decides open points itself, applies clarified features and answers, writes rules and decisions. | resolve, inbox, requests, questions, answers, feature, readiness, archive, wish |
| status | Shows where things stand: rules, tests, features, inbox, trust, runs. | status, progress, features, audit status, nextAction, tests, validation, report |
| review | Quality review of code against the blueprint by a fresh agent with hard checks first. | review, quality, findings, hard checks, report, severity, lint, security |
| release | Chooses the next version and writes the changelog from the blueprint. | release, version, changelog, semantic versioning, unreleased, ship |
| migrate | Upgrades the blueprint format and the shipped rulebook after plugin updates. | migrate, format version, upgrade, backup, dry run, rulebook |
| rebuild-config | Exports a blueprint into one folder and imports it into a new project, ready for a rebuild. | rebuild-export, rebuild-import, export, import, rebuild.md, aspects, choices, layers keep free, models, shortcuts |
| rebuild | Rebuilds the software from the blueprint through a state machine with deterministic gates. | rebuild, state machine, gate, red green, fingerprint, verify, progress, blocked, resume |
| architect | Compares up to three architecture variants with scripted checks and a scored rubric. | architect, architecture, variants, judge, rubric, score, trigger, comparison, tie |
| implement | Builds the planned rules of ready features per area without asking questions. | implement, build, planned, red green promote, run, resume, assumptions, blocked |
| hooks | The four hooks and the launcher: session line, guard, edit log and lint, stop check. | hook, guard, stop, session start, post edit, lint on edit, launcher, lock tests, policy, canary |
| data | The blueprint's file formats, the format version and the rules for keeping them consistent. | format, spec.md, rule table, decision record, audit event, amber.json, inbox, validate, index, IDs |
| api | The command-line contract, machine interface, JSON documents and the hook input and output contract. | CLI, sdd-amber, exit code, --json, schema, preflight, trust, get, export, status.json, reference, hook input |
| integrations | External things the plugin uses: Claude Code mechanics, read-only git, Python, project commands. | Claude Code, manifest, marketplace, git, Python, headless, env var, AgentCore, SDK |
| notify | Sends the generated documents to other systems when they change. | notification, SQS, Kinesis, MQ, REST, webhook, session id, envelope, push |

## Cross-cutting behavior
- Every skill ends with a short summary and a concrete next command; deterministic work is done by the `sdd-amber` command-line program, never by model reasoning.
- Nothing the plugin does ever changes a git repository: committing is always left to the user.
- The plugin works on macOS, Linux, WSL and Windows with Git Bash, and needs Python 3.9 or newer.
