# Phases and lifecycle

A project with sdd-amber goes through up to four phases. This page shows them, tells you which skill to run when, and walks through each phase.

## The lifecycle

```mermaid
flowchart TD
  subgraph START["Start, once"]
    direction LR
    I["init"] --> P["presets"]
    P -- "existing code" --> X["extract"]
  end
  subgraph DAILY["Daily development"]
    direction TB
    W["wish in requests.md"] --> R["resolve"]
    R --> Q{"questions?"}
    Q -- "yes: answer questions.md" --> R
    Q -- "no: rules are planned" --> M["implement"]
    M --> L["release"]
    L -- "next wish" --> W
    S["small change:<br/>ask Claude directly"] --> T["rule, test red, code green"]
    T -- "next change" --> S
  end
  subgraph REBUILD["Rebuild in a new project"]
    direction LR
    E["rebuild-export<br/>(old project)"] --> N["init,<br/>copy the export"] --> O["rebuild-import"] --> B["rebuild"] --> BL["release"]
  end
  P -- "new project" --> W
  X -- "findings" --> R
  DAILY -- "stronger model or<br/>other technology" --> E
  BL -- "assumptions" --> R
  classDef user fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef auto fill:#dcfce7,stroke:#15803d,color:#111827
  classDef stop fill:#fee2e2,stroke:#b91c1c,color:#111827
  class I,P,X,W,R,M,S,E,N,O,B user
  class T,L,BL auto
```

Blue: you do or type it. Green: runs by itself. After a plugin update the blueprint is migrated by itself. `/sdd-amber:status` works at any time.

The inside of the two long runs is drawn on their own pages: [implement](workflow-daily-development.md#step-2-implement-builds-it) and [rebuild](workflow-rebuild.md#step-6-run-the-rebuild).

## Which skill starts which

Some skills are started for you. You can type `/sdd-amber:architect`, `/sdd-amber:review` and `/sdd-amber:release` yourself, but rarely have to.

```mermaid
flowchart LR
  U(["you type"])
  C(["Claude, by itself"])
  RES["resolve"]
  IMP["implement"]
  REB["rebuild"]
  ARC["architect"]
  REV["review"]
  REL["release"]
  MIG["migration<br/>(command line)"]
  U --> RES
  U --> IMP
  U --> REB
  IMP -- "a new wish waits" --> RES
  RES -- "a wish hits a trigger T1-T5" --> ARC
  ARC -- "decision recorded, continue" --> RES
  C -- "a direct request hits a trigger" --> ARC
  C -- "after a larger feature" --> REV
  REV -- "findings in the inbox,<br/>you start resolve" --> RES
  IMP -- "run done, no area blocked" --> REL
  REB -- "run done" --> REL
  ANY["session start or<br/>start of a skill"] -- "plugin newer than blueprint" --> MIG
  classDef user fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef auto fill:#dcfce7,stroke:#15803d,color:#111827
  classDef stop fill:#fee2e2,stroke:#b91c1c,color:#111827
  class U,RES,IMP,REB user
  class C,ARC,REV,REL,MIG,ANY auto
```

Blue: you do or type it. Green: runs by itself.

`implement` and `rebuild` also review their own result. They start the reviewer agent directly, not the skill `review`.

## Which skill when

| Situation | Run |
|---|---|
| Starting a brand-new project | `/sdd-amber:init`, then `/sdd-amber:presets` |
| Adopting sdd-amber in an existing project | `/sdd-amber:init`, `/sdd-amber:presets`, `/sdd-amber:extract`, `/sdd-amber:resolve` |
| Adding a small, clear feature | just ask Claude normally |
| Adding a larger feature, with questions settled first | write the wish into `.amber/inbox/requests.md`, run `/sdd-amber:resolve` (answer `questions.md` and run it again if it asked anything), then `/sdd-amber:implement` |
| Adding a larger feature, the quick way | write the wish into `.amber/inbox/requests.md`, run `/sdd-amber:implement` (it runs `resolve` first) |
| Want to change a rule or add a requirement deliberately | write it into `.amber/inbox/requests.md`, then `/sdd-amber:resolve` |
| "Where are we?" | `/sdd-amber:status` |
| Feature finished / before shipping | `/sdd-amber:review`, then `/sdd-amber:resolve` |
| Shipping a version | `/sdd-amber:release` |
| A big architectural change (runs automatically on triggers T1-T5) | `/sdd-amber:architect <topic>` |
| "What did I ask for, and is it done?" / "Why this architecture?" | `/sdd-amber:status`, or `sdd-amber audit status --open`; details in `.amber/audit/` |
| Plugin updated | nothing, the blueprint is migrated by itself; `/sdd-amber:migrate` only when the session line still says "blueprint format outdated" |
| Rebuild with a better model or another technology | old project: `/sdd-amber:rebuild-export`; new project: `/sdd-amber:init`, copy the export, `/sdd-amber:rebuild-import`, `/sdd-amber:rebuild` |
| Rebuild was interrupted, paused or blocked | `/sdd-amber:rebuild` again in the new project |

## Walkthrough: new project

You start with an empty folder or a fresh repository.

1. `/sdd-amber:init` creates `.amber/` and adds a reference to `.amber/README.md` in `CLAUDE.md` or `AGENTS.md`. It needs no argument and asks nothing. If the project files show a test command, it is stored; otherwise `implement` chooses one later from the language in `layers/tech`.
2. `/sdd-amber:presets` lets you adopt standard practices, for example `docs-split` and `linting`.
3. You develop. Claude reads the rulebook in every session and follows it.

Details: [workflow-new-project.md](workflow-new-project.md).

## Walkthrough: existing project

You have code that was written without sdd-amber.

1. `init` and `presets` as above.
2. `/sdd-amber:extract` cuts the repository into chunks and starts a cheap agent per chunk. The agents write findings into the inbox. Nothing goes into a spec yet.
3. `/sdd-amber:resolve` decides the findings without asking and writes the rules, a decision with its choices and a baseline audit event. You change a choice through a note in `requests.md`.

Details: [workflow-existing-project.md](workflow-existing-project.md) and [extract-from-code-and-history.md](extract-from-code-and-history.md).

## Walkthrough: daily development

Two paths lead to the same build steps.

```mermaid
flowchart TD
  A1["Path A: small and clear<br/>ask Claude"] --> A2["rule written as planned"]
  B1["Path B: larger, or questions first<br/>wish in requests.md"] --> B2["resolve"]
  B2 --> BQ{"questions?"}
  BQ -- "yes: answer questions.md" --> B2
  BQ -- no --> B3["rules written as planned"]
  B3 --> B4["implement"]
  A2 --> RED["tests red"]
  B4 --> RED
  RED --> GREEN["code green"]
  GREEN --> P["rules promoted to implemented"]
  classDef user fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef auto fill:#dcfce7,stroke:#15803d,color:#111827
  classDef stop fill:#fee2e2,stroke:#b91c1c,color:#111827
  class A1,B1,B2,B4 user
  class A2,B3,RED,GREEN,P auto
```

Use `status` at any time. Run `review` after a larger feature. Run `release` when you ship. A big architectural change triggers `architect` by itself.

Details: [workflow-daily-development.md](workflow-daily-development.md).

## Walkthrough: rebuild

You want a stronger model to build the software again from the blueprint and the tests, not from the old code.

1. In the old project: `/sdd-amber:rebuild-export`. It collects everything in `.amber/rebuild/export/`.
2. In a new, empty project: `/sdd-amber:init`, then copy the content of the export folder into `.amber/rebuild/import/`.
3. `/sdd-amber:rebuild-import`. You choose "everything as it was" or name what changes, for example the language.
4. `/sdd-amber:rebuild`. A state machine drives the run. Tests are written and must fail first (red). Then code is written until they pass (green), area by area. Hard checks run at the end. You get a report.
5. `/sdd-amber:resolve` for the assumptions and findings of the rebuild.

Example: [example-rebuild-go-to-nodejs.md](example-rebuild-go-to-nodejs.md). Details: [workflow-rebuild.md](workflow-rebuild.md).

## Walkthrough: maintenance

After a plugin update nothing is left to do. When the plugin is newer than the blueprint, the next session start or the next skill migrates it: it copies `.amber/` to `.amber/.state/backup-<timestamp>/`, applies the format steps in order, refreshes the rulebook and tells you once. If a migration is not possible, nothing is changed and the session line says "blueprint format outdated, run /sdd-amber:migrate"; that skill shows the reason. `sdd-amber migrate --dry-run` shows a plan without changing anything.

## See also

- [concepts.md](concepts.md)
- [skills-reference.md](skills-reference.md)
