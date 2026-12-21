# Workflow: new project

Use this when the project is new or still small, so there is nothing to recover.

## Before you start

- Claude Code 2.1.353 or newer, Python 3.9 or newer, the plugin installed (see the [README](../../README.md)).
- The permission rule `Bash(sdd-amber *)` in your settings (see [configuration.md](configuration.md#permissions)).
- A git repository is useful but not required.

## Step 1: init

Open Claude Code in the project folder and type:

```
/sdd-amber:init a program for a sports club that manages members, yearly fees and events
```

What you will see:

1. A check of Python and of an existing blueprint.
2. A proposal of areas, as a numbered list. For the example: `members`, `fees`, `events`. Together with the three standard areas `data`, `api` and `integrations`, which describe what must survive, which interfaces exist and which external things are used. Answer with numbers, or add your own.
3. The detected test setup, for example `["python", "tests/run.py"]`, the test paths and a JUnit report path. In a new project there may be nothing to detect. Then you say what you plan to use, or leave it empty and add it later in `.amber/amber.json`.
4. A list of the commands that would be trusted. Confirm them. Until you do, hooks and skills do not run project commands.
5. A summary of the files created. `init` also adds a short reference to `.amber/README.md` in `CLAUDE.md` (and `AGENTS.md` if you use it), so that every session loads the rules.

Running `init` again only adds what is missing.

## Step 2: presets

```
/sdd-amber:presets
```

You see the list of presets (built-in, yours and your team's). For a new project, `docs-split` and `linting` are good defaults. The skill shows the exact setup commands and file copies before it runs them. See [presets.md](presets.md).

## Step 3: develop

From now on, Claude reads `.amber/README.md` at the start of every session. It follows the rules there.

**A small, clear feature:** ask Claude as usual.

```
Add the yearly fee: a child pays 30 EUR, an adult 60 EUR.
```

Claude writes the rules as `planned` in `.amber/behavior/fees/spec.md`, records the request in the audit trail, writes tagged tests (red), writes the code (green), and runs `sdd-amber rules promote`. When the work is finished, the rules are `implemented`.

**A bigger feature:** write it into `.amber/inbox/requests.md`, run `/sdd-amber:resolve`, then `/sdd-amber:implement`. See [workflow-daily-development.md](workflow-daily-development.md).

## Step 4: look around

```
/sdd-amber:status
```

Shows rules by status, missing tests, open inbox items and the next action. See [skills-reference.md](skills-reference.md#status).

## What to commit

Commit `.amber/` together with your code. The plugin never commits for you. These files are local and ignored by git (the plugin writes `.amber/.gitignore`): `.state/`, `status.json`, `progress.json`, `inbox/status.json`.

## Tips

- Keep your own wishes short. They are rewritten into atomic requirements anyway.
- If you give a literal instruction (a file format, an exact command line), say so. It becomes a fixed requirement.
- Do not edit `spec.md` tables by hand to change a status. Let Claude run `rules promote`.

## Next

[workflow-daily-development.md](workflow-daily-development.md)
