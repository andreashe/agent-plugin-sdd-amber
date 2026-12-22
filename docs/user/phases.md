# Phases and lifecycle

A project with sdd-amber goes through up to four phases. This page shows them, tells you which skill to run when, and walks through each phase.

## The lifecycle

```
                  ┌───────────────────────────────────────────────┐
 NEW PROJECT      │ init → presets → (develop)                    │
                  └───────────────────────────────────────────────┘
                  ┌───────────────────────────────────────────────┐
 EXISTING PROJECT │ init → presets → extract → resolve → (develop)│
                  └───────────────────────────────────────────────┘
                  ┌───────────────────────────────────────────────┐
 DAILY            │ requests.md → resolve → implement             │
                  │ (or for small things: ask Claude directly)    │
 DEVELOPMENT      │   → spec (planned) → tests red → code green   │
                  │   → implemented     [Stop hook watches]       │
                  │   [big change? → architect: variants → judge] │
                  │ status (any time)   review (after features)   │
                  │ notes → inbox → resolve                       │
                  │ release (when shipping)                       │
                  └───────────────────────────────────────────────┘
                  ┌───────────────────────────────────────────────┐
 REBUILD          │ in the old project:                           │
                  │   resolve (inbox empty) → rebuild-config      │
                  │ in a new session in the target directory:     │
                  │   rebuild:                                    │
                  │   0 setup → 1 architecture → [pause?]         │
                  │   → 1 skeleton                                │
                  │   → per area: 2 tests red → 3 code green      │
                  │   → 4 refactor → 5 hard checks                │
                  │   → 6 review → 7 docs                         │
                  │   → resolve (assumptions & findings)          │
                  └───────────────────────────────────────────────┘
 MAINTENANCE: migrate (after plugin updates that change the format)
```

## Which skill when

| Situation | Run |
|---|---|
| Starting a brand-new project | `/sdd-amber:init`, then `/sdd-amber:presets` |
| Adopting sdd-amber in an existing project | `/sdd-amber:init`, `/sdd-amber:presets`, `/sdd-amber:extract`, `/sdd-amber:resolve` |
| Adding a small, clear feature | just ask Claude normally |
| Adding a larger feature, with questions settled first | write the wish into `.amber/inbox/requests.md`, run `/sdd-amber:resolve` (answer `questions.md` and run it again if it asked anything), then `/sdd-amber:implement` |
| Want to change a rule or add a requirement deliberately | write it into `.amber/inbox/requests.md`, then `/sdd-amber:resolve` |
| "Where are we?" | `/sdd-amber:status` |
| Feature finished / before shipping | `/sdd-amber:review`, then `/sdd-amber:resolve` |
| Shipping a version | `/sdd-amber:release` |
| A big architectural change (runs automatically on triggers T1-T5) | `/sdd-amber:architect <topic>` |
| "What did I ask for, and is it done?" / "Why this architecture?" | `/sdd-amber:status`, or `sdd-amber audit status --open`; details in `.amber/audit/` |
| Plugin updated, warning about format | `/sdd-amber:migrate` |
| Rebuild with a better model | `/sdd-amber:resolve`, `/sdd-amber:rebuild-config`, then in the target directory `/sdd-amber:rebuild` |
| Rebuild was interrupted, paused or blocked | `/sdd-amber:rebuild` again in the target directory |

## Walkthrough: new project

You start with an empty folder or a fresh repository.

1. `/sdd-amber:init` creates `.amber/` and adds a reference to `.amber/README.md` in `CLAUDE.md` or `AGENTS.md`. It needs no argument and asks nothing. If the project files show a test command, it is stored and trusted; otherwise `implement` chooses one later from the language in `layers/tech`.
2. `/sdd-amber:presets` lets you adopt standard practices, for example `docs-split` and `linting`.
3. You develop. Claude reads the rulebook in every session and follows it.

Details: [workflow-new-project.md](workflow-new-project.md).

## Walkthrough: existing project

You have code that was written without sdd-amber.

1. `init` and `presets` as above.
2. `/sdd-amber:extract` cuts the repository into chunks and starts a cheap agent per chunk. The agents write findings into the inbox. Nothing goes into a spec yet.
3. `/sdd-amber:resolve` turns findings into questions. You answer them in `questions.md`. A second `resolve` writes the confirmed rules, decisions and a baseline audit event.

Details: [workflow-existing-project.md](workflow-existing-project.md).

## Walkthrough: daily development

Two paths lead to the same build steps.

```
 Path A (small, clear)           Path B (larger, or questions first)
 ─────────────────────           ───────────────────────────────────
 you ask Claude                  you write the wish in requests.md
   │                               │
   │                             /sdd-amber:resolve  ── questions? ──► you answer, resolve again
   │                               │
   ▼                               ▼
 rules written as planned        rules written as planned
   ▼                               ▼
 tests red → code green          /sdd-amber:implement: tests red → code green
   ▼                               ▼
 rules promoted to implemented   rules promoted to implemented
```

Use `status` at any time. Run `review` after a larger feature. Run `release` when you ship. A big architectural change triggers `architect` by itself.

Details: [workflow-daily-development.md](workflow-daily-development.md).

## Walkthrough: rebuild

You want a stronger model to build the software again from the blueprint and the tests, not from the old code.

1. In the old project: `/sdd-amber:resolve` until the inbox is empty. Then `/sdd-amber:rebuild-config`. You choose which layers to keep, the models per phase, how old code may be used, and the target directory. It creates the target with a copy of the blueprint.
2. Open a new Claude Code session in the target directory. Run `/sdd-amber:rebuild`. A state machine drives the run. Tests are written and must fail first (red). Then code is written until they pass (green), area by area. Hard checks run at the end. You get a report.
3. Run `/sdd-amber:resolve` in the target for the assumptions and findings of the rebuild.

Details: [workflow-rebuild.md](workflow-rebuild.md).

## Walkthrough: maintenance

After a plugin update, the session start line may say "blueprint format outdated, run /sdd-amber:migrate". `migrate` copies the blueprint to a backup, applies the format steps in order and refreshes the rulebook. `sdd-amber migrate --dry-run` shows the plan first.

## See also

- [concepts.md](concepts.md)
- [skills-reference.md](skills-reference.md)
