# Built-in presets

Presets install standard practices into a layer of the blueprint. List them with `sdd-amber presets list`, install with `sdd-amber presets install <name>` (or the `/sdd-amber:presets` skill, which shows commands and file copies first and asks for confirmation).

| Preset | Layer | What it does |
|---|---|---|
| `docs-split` | `docs` | Docs in `docs/user/` and `docs/developer/`, each with an `index.md`, short root README, docs derived from the blueprint. Optional skeleton files `docs/*/index.md` (never overwritten). |
| `linting` | `linting` | Linter and formatter after every edit, no warnings, dev dependencies only. Tools depend on the detected language. |

## Format

```
presets/<name>/
├── preset.json          name, layer, version, description; optional variantOf, setup, amberJson
├── spec.md              layer spec with <!-- amber:layer id=<layer> --> and rules <layer>-1, <layer>-2, ...
├── setup.<language>.json  optional, instead of a fixed setup: tools, setup, amberJson
└── files/               optional files copied into the project (with confirmation, never overwriting)
```

Installing into an empty layer writes `spec.md`, records the decision "Adopted from preset", registers the preset in `amber.json` and plans setup steps and file copies. A filled layer, another installed version or a related variant is never overwritten or merged: `inbox/preset-<name>-conflict.md` is written instead. Installing the same version twice does nothing.

## Variants

A preset can be a variant of another one by setting `"variantOf": "<base>"` in `preset.json` (for example `linting-strict` of `linting`). Variants are listed under their base preset. Installing a variant while the base or another variant is installed counts as a conflict. See `docs/developer/writing-presets.md`.

## The `linting` preset by language

`setup.<language>.json` is chosen by the languages `sdd-amber detect` returns: `javascript`, `typescript` (when both are detected, only `typescript` is used), `python`, `rust`, `go`. With several languages the setup steps and `lintRules` entries of all of them are combined. Each setup sets `lintOnEdit`, `lintRules` (`{file}` is the edited file) and `lintCheckCommand`; all commands are argument lists. Command trust is recorded only after you confirm the commands.

| Language | Tools | Install |
|---|---|---|
| javascript | ESLint + Prettier | `npm install --save-dev eslint prettier` |
| typescript | ESLint + typescript-eslint + Prettier | `npm install --save-dev eslint typescript-eslint prettier` |
| python | Ruff (lint + format) | `uv add --dev ruff` |
| rust | Clippy + rustfmt | `rustup component add clippy rustfmt` |
| go | golangci-lint + gofmt | `go get -tool github.com/golangci/golangci-lint/v2/cmd/golangci-lint@latest` |

Python default: `uv` is the single default, and the commands use `uv run ruff ...`. Without uv, install Ruff with `python -m pip install ruff` into the project's virtual environment and replace `uv run ruff` by `python -m ruff` in `lintRules` and `lintCheckCommand`.

**No supported language detected:** the rules are installed, the tools section says "None chosen yet.", `amber.json` gets no lint settings, and `inbox/preset-linting-no-language.md` (kind `question`) asks which tools to use. Record the choice as a decision.
