# Writing presets

A preset installs a standard practice into one layer of the blueprint: rules, optional setup commands, optional files, optional `amber.json` settings. Two presets ship with the plugin (`docs-split`, `linting`). You can write your own for yourself or your team.

## Folder format

```
presets/<name>/
+-- preset.json              required
+-- spec.md                  required: the content of the layer's spec.md
+-- setup.<language>.json    optional, instead of a fixed "setup" in preset.json
+-- files/                   optional: files copied into the project
```

The folder name must equal `name` in `preset.json`. `sdd-amber presets list` shows an invalid preset with its first error (missing file, bad JSON, wrong name, schema violation).

### `preset.json`

```json
{
  "name": "linting-strict",
  "layer": "linting",
  "version": "1.0.0",
  "description": "Linter and formatter after every edit, warnings are errors.",
  "variantOf": "linting",
  "setup": [
    { "description": "Install the linter as a dev dependency",
      "command": ["npm", "install", "--save-dev", "eslint", "prettier"] }
  ],
  "amberJson": { "lintOnEdit": true }
}
```

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | same pattern as area IDs: `[a-z][a-z0-9]*(-[a-z0-9]+)*` |
| `layer` | yes | the layer the preset fills (`docs`, `linting`, or a layer you added) |
| `version` | yes | semantic version `1.0.0` |
| `description` | yes | one line, shown by `presets list` |
| `variantOf` | no | name of the base preset (see variants) |
| `setup` | no | list of `{description, command}`; `command` is an **argument list**, never a shell string |
| `amberJson` | no | top-level `amber.json` keys to merge; existing values are shown before they are replaced. `formatVersion`, `installedPresets` and `counters` are never touched |

Schema: `templates/schemas/preset.schema.json`.

### `spec.md`

The content that becomes the layer's `spec.md`. Rules:

- first lines: `# <Title>`, then `<!-- amber:layer id=<layer> -->` with the target layer's ID;
- rules are numbered from 1 with IDs `<layer>-<n>` (`docs-1`, `linting-1`);
- layer rules are language-independent; concrete tools go in a separate `## Current tools (replaceable)` section after `## Rules`;
- most layer rules use `Verify: review`, status `planned`, `Since` `—`, `Decision` `—`;
- keep the sections `Purpose`, `Rules`, `Current tools (replaceable)`, `Fixed requirements`, `Rationale` as in the built-in presets;
- give every rule a `Rationale` entry (`Basis: derived` or `stated`).

Copy `presets/docs-split/spec.md` as a starting point.

### `setup.<language>.json`

Used when the steps depend on the project language. `<language>` is a value `sdd-amber detect` returns (`javascript`, `typescript`, `python`, `rust`, `go`). When both `javascript` and `typescript` are detected only `typescript` is used. With several languages the steps and `lintRules` entries of all of them are combined.

```json
{
  "tools": "Ruff (lint and format), installed as a dev dependency with uv",
  "setup": [ { "description": "Add Ruff as a dev dependency", "command": ["uv", "add", "--dev", "ruff"] } ],
  "amberJson": {
    "lintOnEdit": true,
    "lintRules": [ { "glob": "**/*.py",
                     "format": ["uv", "run", "ruff", "format", "{file}"],
                     "lint":   ["uv", "run", "ruff", "check", "--no-fix", "{file}"] } ],
    "lintCheckCommand": ["uv", "run", "ruff", "check", "."]
  }
}
```

`tools` text goes into the `Current tools (replaceable)` section. If no setup file matches the detected languages, the rules are installed, the tools section says "None chosen yet.", and no question is written. Install the preset again once a language is known (project files or `layers/tech`): the tools are filled in (`action` `completed`).

### `files/`

Files below `files/` are copied to the same relative path in the project (for `docs-split`: `docs/user/index.md`, `docs/developer/index.md`). **An existing file is never overwritten**; it is reported and skipped.

## What installation does

```
presets install <name>
  winner = first source that has the name (user > team > built-in), others shown as "shadowed"
  same name and version already installed ----------------> nothing happens
  layer empty (spec.md equals the template)
     -> write spec.md, decision "Adopted from preset <name> v<version>" (Origin: user),
        merge amberJson, record in amber.json installedPresets (with the chosen languages)
     -> plan setup commands and file copies (run only with --run-setup, after the user confirmed)
     -> setup not run: installedPresets.<name>.setupPending = the commands, .deferred = lintOnEdit;
        the next implement run executes them in its tools step and then applies the deferred settings (D00118)
  layer has content, other version installed, or a related variant installed
     -> never overwrite or merge: write inbox/preset-<name>-conflict.md (kind: question)
```

`--dry-run` prints the plan. The skill shows the exact commands and target paths, asks for confirmation, then runs `--run-setup`. Command trust for new commands is recorded only after that confirmation.

## Sources and locations

| Source | Location | Rank |
|---|---|---|
| user | `~/.amber/presets/<name>/` (override with `SDD_AMBER_HOME`) | 1 (wins) |
| team | every directory in `amber.json` → `presetSources` (relative to the project root, or absolute). The plugin never clones or fetches; keep the checkout up to date yourself | 2 |
| built-in | `<plugin>/presets/` | 3 |

Set up a team source:

```
git clone git@example.com:team/amber-presets.git ../amber-presets      # you, not the plugin
# amber.json
"presetSources": ["../amber-presets"]
```

## Variants

A variant is a preset with `"variantOf": "<base>"`. It fills the same layer with different rules.

- `presets list` shows variants under their base.
- Installing a variant while the base **or another variant of the same base** is installed is a conflict: the conflict file explains why. You switch deliberately (supersede the old rules through `resolve`), the plugin does not swap them silently.

### Worked example: `linting-strict` and `linting-relaxed`

The built-in `linting` preset says: linter and formatter after every edit, no warnings. A team wants two flavours.

```
~/.amber/presets/
+-- linting-strict/
|   +-- preset.json        variantOf: linting
|   +-- spec.md
|   +-- setup.python.json
+-- linting-relaxed/
    +-- preset.json        variantOf: linting
    +-- spec.md
```

`linting-strict/preset.json`:

```json
{ "name": "linting-strict", "layer": "linting", "version": "1.0.0",
  "variantOf": "linting",
  "description": "Strict: lint on every edit, warnings are errors, complexity limit." }
```

`linting-strict/spec.md` (shortened):

```markdown
# Linting rules

<!-- amber:layer id=linting -->

## Purpose
Code quality is enforced by tools after every change.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| linting-1 | A linter and a formatter run after every file change. | planned | — | review | — |
| linting-2 | Linter warnings count as errors; a change with warnings is not finished. | planned | — | review | — |
| linting-3 | A function with a cyclomatic complexity above 10 is refactored. | planned | — | review | — |

## Current tools (replaceable)
- Chosen per language by `setup.<language>.json`.

## Fixed requirements
| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|

## Rationale
| Rules | Reason | Basis | Origin |
|---|---|---|---|
| linting-1, linting-2, linting-3 | The team wants problems found while the code is fresh. | stated | — |
```

`linting-strict/setup.python.json` adds `--select` rules to the Ruff call (`["uv","run","ruff","check","--no-fix","--select","E,F,C901","{file}"]`). `linting-relaxed` has the same layout with rules that allow warnings during development (`lintOnEdit: false`, linting only in `lintCheckCommand`).

Install:

```
sdd-amber presets list
sdd-amber presets install linting-strict --dry-run
sdd-amber presets install linting-strict        # then confirm commands in the skill
```

### Worked example: `docs-simple`

A variant of `docs-split` for small projects: one `docs/` folder with `index.md`, no user/developer split.

```json
{ "name": "docs-simple", "layer": "docs", "version": "1.0.0", "variantOf": "docs-split",
  "description": "All documentation in docs/ with one index.md; short README." }
```

`spec.md` has rules `docs-1` (documentation lives in `docs/` with an `index.md` that lists every document), `docs-2` (README stays short, links into `docs/`), `docs-3` (docs are an output, derived from `behavior/` and `layers/tech`). `files/docs/index.md` is a one-page skeleton. Install it **instead of** `docs-split`; installing both is a conflict.

## Testing a preset

1. Check the format: `sdd-amber presets list --json` must list it without an `invalid` entry.
2. Dry run in a scratch project: `sdd-amber init-blueprint`, then `sdd-amber presets install <name> --dry-run`. Read the planned spec, setup and file copies.
3. Real install into the scratch project, then `sdd-amber validate`: no errors, and rule IDs `<layer>-<n>` are valid.
4. Install again: nothing changes (idempotent).
5. For `setup.<language>.json`: run `sdd-amber detect` in a sample project of that language and check which file is chosen.
6. For built-in presets add cases to `tests/test_builtin_presets.py` (format, rules, setup files). For user presets a quick unittest can call `presets.sources.check_preset`.
7. Never put credentials or absolute user paths into a preset.

## Checklist

- [ ] folder name = `name`, valid semver `version`, one-line `description`
- [ ] `spec.md` has the layer marker and `<layer>-<n>` IDs numbered from 1
- [ ] every rule has a `Rationale` entry
- [ ] commands are argument lists
- [ ] no setup step runs without confirmation (the skill ensures that; do not work around it)
- [ ] `files/` contains only files you accept to see skipped when they already exist
