# Example: rebuild a Go calculator with Node.js

This example goes through a rebuild step by step. The program is a small calculator: a page in the browser, a server written in Go that calculates, and a WebSocket between them. It should be rebuilt with Node.js. Its behavior and its dark design stay.

The explanation behind the steps is in [workflow-rebuild.md](workflow-rebuild.md). The outputs of the `sdd-amber` commands below are real, with shortened paths. The skills show the same content in their own words.

## What you start with

```
projects/
+-- calculator/           the old project, written in Go
    +-- go.mod, main.go, ...
    +-- CHANGELOG.md
    +-- .amber/           its blueprint
```

The blueprint contains, among other things:

| Rule | Text |
|---|---|
| calculator-1 | The calculator adds, subtracts, multiplies and divides two numbers. |
| calculator-2 | Dividing by zero shows "Error" instead of a number. |
| tech-1 | The server is written in Go. |
| tech-2 | Browser and server talk over a WebSocket. |
| design-1 | The calculator has a dark theme. |

There is also one open note in the inbox, `later.md`.

## Step 1: export (old project)

Open Claude Code in `projects/calculator`:

```
/sdd-amber:rebuild-export
```

Suppose somebody has typed a stray `F` in front of the title of decision D00001. The command behind the skill then reports:

```text
nothing was exported: the blueprint has 1 validation error(s)
  first line must be '# D<nnnnn> – <title>' (.amber/behavior/calculator/decisions/D00001-division-by-zero-shows-an-error.md:1)
```

You do not have to do anything: the skill removes the character, exports again and names the repair in its summary. The second try succeeds:

```text
exported to projects/calculator/.amber/rebuild/export
aspects:
  1. Programming language (language): go
  2. Framework (framework): Gorilla WebSocket
  3. Other technology (structure, storage, tools) (tech): The server is written in Go.; Browser and server talk over a WebSocket.
  4. Design (design): The calculator has a dark theme.
open inbox items: later.md
for information: 2 rule(s) without a test, 3 verified by review only, 0 shortcut(s)
next: read .amber/rebuild/export/START-HERE.md
```

The export folder now holds everything:

```
.amber/rebuild/export/
+-- START-HERE.md
+-- manifest.json
+-- CHANGELOG.md
+-- blueprint/
+-- inbox/later.md
```

## Step 2: create the new project

Make an empty folder next to the old one, open Claude Code **there** and create a blueprint:

```
mkdir calculator-node
cd calculator-node
claude
/sdd-amber:init
```

`init` asks nothing. It creates `.amber/` with the empty folder `.amber/rebuild/import/`.

## Step 3: copy the export

Copy the **content** of the export folder into the import folder. On Linux, macOS or Git Bash, in `calculator-node`:

```
cp -r ../calculator/.amber/rebuild/export/. .amber/rebuild/import/
```

In PowerShell:

```powershell
Copy-Item ..\calculator\.amber\rebuild\export\* .amber\rebuild\import\ -Recurse
```

This is the only copy you make. If you forget it, the next step tells you:

```text
sdd-amber: there is no export in .amber/rebuild/import. In the old project run /sdd-amber:rebuild-export, copy the content of its folder .amber/rebuild/export into .amber/rebuild/import of this project, then run /sdd-amber:rebuild-import here.
```

## Step 4: import and say what changes

```
/sdd-amber:rebuild-import
```

You see the four aspects from step 1 and one question:

- Everything as it was
- Choose what changes

Choose the second one and answer:

```
1 Node.js, 2 ws for the WebSocket
```

Everything you do not name stays. No more questions follow. The result (three rules are built; the two technology rules are decided again):

```text
imported the blueprint of calculator: 3 rule(s) to build
layers set free: tech
defaults: old code none, pause after architecture no, review at the end yes, models architect opus, judge sonnet, tests sonnet, implement sonnet, verify sonnet, review opus
next:
  1. Optional: put more material (notes, screenshots, interface descriptions) into .amber/rebuild/import/. Edit your wishes in .amber/rebuild/import/choices.md and the settings in .amber/rebuild.md.
  2. Optional: write new or changed behavior into .amber/inbox/requests.md and run /sdd-amber:resolve.
  3. 1 open inbox item(s) came with the export. Run /sdd-amber:resolve now if they should be part of the rebuild, or leave them for later.
  4. Run /sdd-amber:rebuild in this project.
```

Your choice is in `.amber/rebuild/import/choices.md`:

```text
- Change: Programming language (was: go) → Node.js
- Change: Framework (was: Gorilla WebSocket) → ws for the WebSocket
- Adapt: Other technology (structure, storage, tools) (see the rules of `layers/tech`), as far as the changes above need it
- Keep: Design (see the rules of `layers/design`)
```

## Step 5: add more, if you like

- **A picture or a note for the rebuild:** put `screenshot.png` or `notes.md` into `.amber/rebuild/import/`. The rebuild reads them.
- **A new function:** write it into `.amber/inbox/requests.md`, for example "The calculator shows the last ten calculations", and run `/sdd-amber:resolve`. It is built together with the rest.
- **The old note `later.md`:** it already lies in the inbox. The same `/sdd-amber:resolve` handles it.

Skip this step if you have nothing to add.

## Step 6: rebuild

Start Claude Code in a mode that accepts file edits, otherwise you confirm every file:

```
claude --permission-mode acceptEdits
/sdd-amber:rebuild
```

What happens now:

1. The architect reads the rules, `choices.md` and your material, and decides the technology with Node.js and `ws`.
2. The run goes on by itself; there is no pause and no question.
3. The project skeleton is created, then tests and code, area by area.
4. All checks run. Another model reviews the code, its findings are fixed and reviewed again. The documentation is written, then version and changelog. The changelog of the old project appears in the project root.

You can close the session at any time. `/sdd-amber:rebuild` continues where it stopped. Progress: `sdd-amber rebuild status`.

## Step 7: finish

Read the report `.amber/inbox/rebuild-report-<date>.md`. Its first line is `passed`, `passed-with-unverified` or `failed` ([what they mean](workflow-rebuild.md#reading-the-report)). Then:

```
/sdd-amber:resolve
```

handles the assumptions of the rebuild. You commit the new project yourself. From here on it is a normal project, see [workflow-daily-development.md](workflow-daily-development.md). The old project was not changed and can be kept or archived.

## Variations

| You want | Do this |
|---|---|
| the same technology, only a stronger model | step 4: "Everything as it was"; set the models in `.amber/rebuild.md` |
| only a new design | step 4: `4 light theme, larger buttons` |
| to leave the framework to the architect | step 4: `1 Node.js, 2` |
| to let the architect look at the old code | set `old-code: reference-only` in `.amber/rebuild.md`, start with `claude --add-dir ../calculator` |
| to review the design before code is written | set `pause-after-architect: yes` in `.amber/rebuild.md`; after the pause start `/sdd-amber:rebuild` again |
| to change your mind before step 6 | run `/sdd-amber:rebuild-import` again and choose to replace the blueprint |

## See also

- [workflow-rebuild.md](workflow-rebuild.md)
- [troubleshooting.md](troubleshooting.md#the-import-refuses-to-run)
