# Integration guide

**Integration** means letting another system — a dashboard, a ticket system, a CI job, a chat bot — read and drive sdd-amber without a human sitting in the terminal. This guide is for a developer who knows JSON and the command line, but not the plugin's internals.

Everything the plugin knows is available as JSON. Everything a person can do can also be done by a program. The Markdown files in `.amber/` stay the place where people read and write; JSON is the stable interface for programs.

All examples in this guide come from the sample project `examples/club-manager` (members, fees, events). The scripts in [examples/](../../examples/integration/) run against a copy of it in the plugin's tests, so what you read here is what the tools print.

## Which page answers which question

| Question | Page |
|---|---|
| What can I do from outside, and what is off limits? | [overview.md](overview.md) |
| Which file tells me whether a human must act / which questions are open / whether a feature is done / how far the build is? | [files.md](files.md), one page per file in [files/](files/index.md) |
| Which requirements are covered by rules, built, and proven by tests? | [requirement-coverage.md](requirement-coverage.md) |
| How do I name a rule, decision or question, and how do I look it up? | [references.md](references.md) |
| Which command, with which arguments, exit codes and JSON? | [cli.md](cli.md) |
| How do I start a skill (resolve, implement, rebuild …) without a person? | [headless-skills.md](headless-skills.md) |
| I want a complete scenario with commands and JSON at every step | [recipes.md](recipes.md) |
| Which JSON Schemas exist, and may fields change? | [schemas.md](schemas.md) |
| Something does not work | [troubleshooting.md](troubleshooting.md) |
| Get every change pushed to SQS, Kinesis, Amazon MQ or a REST endpoint | [notifications.md](agentcore/notifications.md) |
| Show the plugin's questions in my own front end and send answers back | [request.md](files/request.md) |
| Running sdd-amber on AWS (Bedrock AgentCore) | [agentcore/](agentcore/README.md) |

## Quick start (ten lines)

```sh
cd club-manager                                  # a project with a .amber/ folder
sdd-amber status --json | jq '.nextAction'       # live, or read .amber/status.json (may be a little old)
```

```json
{ "who": "user", "what": "answer-questions", "command": "/sdd-amber:resolve", "ref": "file:.amber/inbox/questions.md", "hint": "Answer the open questions in .amber/inbox/questions.md, then run /sdd-amber:resolve." }
```

1. Read `nextAction.what` — one of `none`, `answer-questions`, `run-resolve`, `run-implement`, `resume-run`, `run-rebuild`, `fix-blocked`, `run-migrate`, `update-plugin`, `trust-commands`, `fix-validation`.
2. `answer-questions`: show `sdd-amber inbox status --json` → `questions` to a person and write the answers with `sdd-amber inbox answer Q1 --select b`.
3. `run-resolve` / `run-implement` / `resume-run` / `run-rebuild`: start the skill in `nextAction.command` headless (`claude -p "/sdd-amber:resolve" …`, see [headless-skills.md](headless-skills.md)).
4. Anything else needs a person (the `hint` says what). Then read `status` again. A complete, bounded loop is [examples/poll-next-action.sh](../../examples/integration/poll-next-action.sh).

Every command in this guide is run from the project directory, or with `sdd-amber -C <project> …`. If `sdd-amber` is not on the `PATH`, call `<plugin>/bin/sdd-amber` (or `bin/sdd-amber.cmd` on Windows).
