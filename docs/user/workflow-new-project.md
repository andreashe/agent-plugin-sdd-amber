# Workflow: new project

How to start a project with sdd-amber, and what the normal development cycle looks like from the empty folder to the first release. Use this page when the project is new or still small. For existing code see [workflow-existing-project.md](workflow-existing-project.md).

## The whole way on one page

```mermaid
flowchart TD
  A["init"] --> B["presets (optional)"] --> C["describe the project<br/>in requests.md"]
  C --> D["resolve"]
  D --> Q{"questions?"}
  Q -- "yes: answer questions.md" --> D
  Q -- no --> E["implement"]
  E --> F["tests red, code green,<br/>review, version"]
  F --> G{"what next?"}
  G -- "bigger wish" --> C
  G -- "small change" --> H["ask Claude"]
  H --> G
  classDef user fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef auto fill:#dcfce7,stroke:#15803d,color:#111827
  classDef stop fill:#fee2e2,stroke:#b91c1c,color:#111827
  class A,B,C,D,E,H user
  class F auto
```

Blue: you do or type it. Green: runs by itself. At any time: `/sdd-amber:status`. Before shipping: `/sdd-amber:review` and `/sdd-amber:release`.

| You want | You do |
|---|---|
| start | `/sdd-amber:init` |
| tell what the software should do | write into `.amber/inbox/requests.md` |
| turn that into rules, get the open questions | `/sdd-amber:resolve` |
| have it built | `/sdd-amber:implement` |
| know what is next | `/sdd-amber:status` |

## Before you start

- Claude Code 2.1.353 or newer, Python 3.9 or newer, the plugin installed (see the [README](../../README.md)).
- The permission rule `Bash(sdd-amber *)` in your settings (see [configuration.md](configuration.md#permissions)).
- A git repository is useful but not required.

## Step 1: init

Open Claude Code in the project folder and type:

```
/sdd-amber:init
```

No argument and no questions: `init` does not need to know anything about the project yet. What you will see:

1. A check of Python and of an existing blueprint.
2. The creation of `.amber/` with the three standard areas `data`, `api` and `integrations`, the six layers and `inbox/requests.md`. Further areas are created later by `resolve` when your wishes need them.
3. If the project files already show a test command (for example a `go.mod` gives `go test ./...`), it is stored in `.amber/amber.json`. In a new project there is usually nothing to detect; then `implement` chooses the command itself from the language in `layers/tech`.
4. A summary of the files created. `init` also adds a short reference to `.amber/README.md` in `CLAUDE.md` (and `AGENTS.md` if you use it), so that every session loads the rules.

The folder `.amber/rebuild/import/` is only for [rebuilds](workflow-rebuild.md). Ignore it in a normal project. Running `init` again only adds what is missing.

## Step 2: presets (optional)

```
/sdd-amber:presets
```

You see the list of presets (built-in, yours and your team's). For a new project, `docs-split` and `linting` are good defaults. The skill shows the exact setup commands and file copies before it runs them. See [presets.md](presets.md).

## Step 3: describe the project

Open `.amber/inbox/requests.md` and write below the comment what you want, in your own words. Five to twenty lines are enough for a start. Useful points:

| Point | Example |
|---|---|
| What it is for | A small program for our sports club: who is a member, who has paid. |
| What it does | Members have a name, a birthday and a joining date. A child pays 30 EUR a year, an adult 60 EUR. |
| Why | The treasurer keeps a spreadsheet and makes mistakes. |
| Technology, if you care | A command line program in Python. |
| Fixed formats, literally | The bank export has exactly the columns `name;iban;amount`. |
| What it must not do | No online payment. |

What you leave out is either decided sensibly and written down, or asked. If you prescribe a technology, it is used. If you do not, a larger project gets a short [comparison of architectures](architecture-comparison.md).

## Step 4: resolve

In a hurry? Skip this step: `/sdd-amber:implement` runs `resolve` by itself when a wish waits ([all cases](workflow-daily-development.md#waiting-wishes-resolve-runs-first)). For the first version of a project, the look at the rules between the two steps is worth it.

```
/sdd-amber:resolve
```

Your text becomes rules with IDs, for example `fees-1: A child pays 30 EUR per year`. They have the status `planned`. If something important is open, you find questions in `.amber/inbox/questions.md`:

```
## Q1 [fees] Until which age is a member a child?
- Select: one
- Options:
  - a: until the 14th birthday
  - b: until the 18th birthday
- Suggested: b
- Answer: b
```

Fill in the `Answer:` lines and run `/sdd-amber:resolve` again. Repeat until it reports nothing open. Now is the cheapest moment to read the rules in `.amber/behavior/<area>/spec.md`: they are short, and correcting a sentence costs less than correcting code. Write corrections into `requests.md` and run `resolve` again.

## Step 5: implement

```
/sdd-amber:implement
```

It asks nothing. For every area it writes tests from the rules, sees them fail, writes the code until they pass, and sets the rules to `implemented`. Then a fresh reviewer checks the result, the documentation is written, and the version and changelog are set. Interrupted? Type the same command again.

Try the program. What does not match your idea goes into `requests.md`.

## Step 6: keep developing

From now on, Claude reads `.amber/README.md` at the start of every session and follows the rules there. There are two ways to change something.

**A small, clear change:** ask Claude as usual.

```
Add a reduced yearly fee: students pay 40 EUR.
```

Claude writes the rule as `planned`, records the request in the audit trail, writes a tagged test (red), writes the code (green), and runs `sdd-amber rules promote`. When the work is finished, the rule is `implemented`.

**A bigger change, or one with open questions:** `requests.md`, then `/sdd-amber:implement`. Run `/sdd-amber:resolve` before it when you want to read the rules first, like in steps 3 to 5.

**A bug:** describe what happens and what should happen. If a rule already says it, Claude writes a test that shows the bug and fixes the code. If no rule covers it, the rule comes first.

**Refactoring, formatting, dependency updates:** just ask. No rule changes, so there is no extra work.

Details, the threshold between the two ways, pause and resume: [workflow-daily-development.md](workflow-daily-development.md).

## Step 7: look around, review, release

```
/sdd-amber:status
```

shows rules by status, missing tests, open inbox items and the next action. Begin a working day with it. See [skills-reference.md](skills-reference.md#status).

Before you ship, run `/sdd-amber:review` and `/sdd-amber:resolve` for its findings, then `/sdd-amber:release`. It proposes the version and writes `CHANGELOG.md` from the rules.

## A typical week

| Day | What happens | Command |
|---|---|---|
| Monday | You note three wishes from the club meeting. | `requests.md`, `/sdd-amber:resolve` |
| Monday | Two questions come back, you answer them. | `questions.md`, `/sdd-amber:resolve` |
| Tuesday | The features are built while you do something else. | `/sdd-amber:implement` |
| Wednesday | You try it, one text is wrong. | ask Claude directly |
| Thursday | Somebody asks why children pay until 18. | `/sdd-amber:status`, or read the decision in `.amber/behavior/fees/decisions/` |
| Friday | You ship. | `/sdd-amber:review`, `/sdd-amber:release`, then you commit and tag |

## What to commit

Commit `.amber/` together with your code. The plugin never commits for you. These files are local and ignored by git (the plugin writes the `.gitignore` files): `.state/`, `status.json`, `progress.json`, `inbox/status.json`, `rebuild/export/`.

## Tips

- Keep your own wishes short. They are rewritten into atomic requirements anyway.
- Say why. The reason is stored with the rule and prevents a later model from "correcting" something you wanted.
- If you give a literal instruction (a file format, an exact command line), say so. It becomes a fixed requirement.
- Do not edit `spec.md` tables by hand to change a status. Let Claude run `rules promote`.
- After a plugin update there is nothing to do: the blueprint is migrated by itself.

## Next

- [workflow-daily-development.md](workflow-daily-development.md)
- [workflow-rebuild.md](workflow-rebuild.md), when a stronger model or another technology should build the software again
