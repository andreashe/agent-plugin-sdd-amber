# Presets

A preset installs a standard practice into one layer of the blueprint: rules, and optionally setup commands and files. Typical examples are "how we document" and "how we lint".

## List and install

```
/sdd-amber:presets                  # list, choose, install
/sdd-amber:presets docs-split       # skip the selection
sdd-amber presets list              # the same list from the command line
```

Real output of `sdd-amber presets list`:

```
docs-split v1.0.0 (layer docs, built-in, not installed): Documentation in docs/ split into user and developer folders, each with an index, and a short README.
linting v1.0.0 (layer linting, built-in, not installed): Linter and formatter after every edit, no warnings; tools chosen per detected language.
```

The skill shows the exact setup commands and the files it would copy, and asks for confirmation before it runs anything. The lint commands it stores in `amber.json` are used from then on. It never overwrites a project file. A conflicting file is reported and skipped.

Installing the same preset and version twice changes nothing.

## Built-in presets

| Preset | Layer | What it does |
|---|---|---|
| `docs-split` | `docs` | Docs live in `docs/user/` and `docs/developer/`, each with an `index.md`. The root README stays short. Docs are derived from the blueprint and never a source for it. Can copy skeleton `index.md` files (never overwriting). |
| `linting` | `linting` | A linter and a formatter run after every edit, no warnings, tools as project dev dependencies, configuration in the repository. Heavy analysis (for example SonarQube) belongs to `review` or CI. Sets `lintOnEdit`, `lintRules` and `lintCheckCommand` in `amber.json`. |

### Linting tools by language

`sdd-amber detect` finds the languages. With several languages, the steps and `lintRules` entries of all of them are combined. When both JavaScript and TypeScript are detected, only the TypeScript setup is used.

| Language | Tools | Install command |
|---|---|---|
| JavaScript | ESLint + Prettier | `npm install --save-dev eslint prettier` |
| TypeScript | ESLint + typescript-eslint + Prettier | `npm install --save-dev eslint typescript-eslint prettier` |
| Python | Ruff (lint and format) | `uv add --dev ruff` |
| Rust | Clippy + rustfmt | `rustup component add clippy rustfmt` |
| Go | golangci-lint + gofmt | `go get -tool github.com/golangci/golangci-lint/v2/cmd/golangci-lint@latest` |

For Python, the commands use `uv run ruff ...`. Without `uv`, install Ruff with `python -m pip install ruff` into the project's virtual environment and replace `uv run ruff` by `python -m ruff` in `lintRules` and `lintCheckCommand`.

If no supported language is found, the rules are installed and the tools stay "None chosen yet." without a question. Once a language is known (project files or the `layers/tech` decision), the next `/sdd-amber:implement` fills in the tools by itself and records a decision (running `/sdd-amber:presets linting` again does the same). Lint on edit (`lintOnEdit`) is switched on only after the setup commands ran: with `--run-setup` at once, otherwise the next implement run installs the tools in its `tools` step, makes the project lint check pass and then switches it on. Until then the registry entry in `amber.json` holds `setupPending` and `deferred`.

## Your own presets

Put a preset folder under `~/.amber/presets/<name>/`. Set the environment variable `SDD_AMBER_HOME` to use `$SDD_AMBER_HOME/presets` instead. User presets are available in all your projects.

```
~/.amber/presets/my-docs/
├── preset.json     name, layer, version, description
├── spec.md         the layer rules, numbered docs-1, docs-2, ...
└── files/          optional files to copy into the project
```

How to write one: [developer/writing-presets.md](../developer/writing-presets.md).

## Team presets

A team shares presets in a folder that everyone keeps up to date, for example a checkout of a team repository. List the local directories in `.amber/amber.json`:

```json
"presetSources": ["../team-presets", "/srv/shared/amber-presets"]
```

Each directory contains preset folders. The plugin never clones or fetches. You update the checkout yourself.

## Which source wins

If the same name exists in several places, the first one wins and the others are shown as "shadowed":

```
1. user presets      ~/.amber/presets  (or $SDD_AMBER_HOME/presets)
2. team presets      the directories in presetSources
3. built-in presets  shipped with the plugin
```

## Conflicts

A preset is installed only into an empty layer (its `spec.md` is still the template). Otherwise nothing is overwritten or merged. The skill writes `.amber/inbox/preset-<name>-conflict.md`, a question that lists the differences. `/sdd-amber:resolve` then handles it with you. The same applies when another version of the same preset is installed, and when you install a variant (`variantOf`) while the base or another variant is installed.

## Result in amber.json

```json
"installedPresets": { "docs-split": { "version": "1.0.0", "source": "built-in", "decision": "D00002" } }
```

An installation also creates a decision record "Adopted from preset" (origin: you).
