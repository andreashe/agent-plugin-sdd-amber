# JSON Schemas

Every JSON document the plugin writes or prints has a JSON Schema (draft 2020-12) in the plugin's `templates/schemas/` folder: one file per document, named `<name>.schema.json`; the `$id` is `sdd-amber/<name>`. The same name appears in the document itself as `"schema": "sdd-amber/<name>"` next to `"schemaVersion"`.

## Versioning rule

- A document starts with `schema` and `schemaVersion` (currently `1` for every schema).
- **Within a `schemaVersion` fields are only added, never removed or renamed**, and their meaning does not change. A reader must therefore ignore keys it does not know. A change that removes or changes a field raises `schemaVersion`; the plugin never changes the version silently.
- The enum values (states, results, kinds) are the ones documented here; code defensively anyway and treat an unknown state as "needs a person".
- Markdown file formats may change; they are versioned with `formatVersion` in `amber.json` and converted by `/sdd-amber:migrate`. Programs that read the JSON views are not affected by such changes.
- Conventions in all documents: camelCase keys, ISO 8601 timestamps with offset, paths relative to the blueprint root with forward slashes, `null` for "not known", UTF-8, two-space indentation. The committed `audit/index.json` has no timestamps.
- Written files are replaced atomically, so a reader never sees half a file.

## The schemas

### Files and documents to read

| Name | `schema` value | Version | File | Describes |
|---|---|---|---|---|
| `status` | `sdd-amber/status` | 1 | `templates/schemas/status.schema.json` | Project status (.amber/status.json, sdd-amber status --json) |
| `inbox-status` | `sdd-amber/inbox-status` | 1 | `templates/schemas/inbox-status.schema.json` | Inbox state (.amber/inbox/status.json, sdd-amber inbox status --json) |
| `request` | `sdd-amber/request` | 1 | `templates/schemas/request.schema.json` | Questions, answers and new requests for other systems (.amber/inbox/request.json) |
| `notification` | — (`type` = `amber`) | 1 | `templates/schemas/notification.schema.json` | Message to a notification target |
| `notify-state` | `sdd-amber/notify-state` | 1 | `templates/schemas/notify-state.schema.json` | What each notification target received (.amber/.state/notify.json) |
| `audit-index` | `sdd-amber/audit-index` | 1 | `templates/schemas/audit-index.schema.json` | Audit index (.amber/audit/index.json, sdd-amber audit status --json) |
| `evidence` | `sdd-amber/evidence` | 1 | `templates/schemas/evidence.schema.json` | What the reviewer confirmed and which gaps were accepted (.amber/audit/evidence.json) |
| `progress` | `sdd-amber/progress` | 1 | `templates/schemas/progress.schema.json` | Run progress (.amber/progress.json) |
| `last-run` | `sdd-amber/last-run` | 1 | `templates/schemas/last-run.schema.json` | Skill result (.amber/.state/last-run/<skill>.json) |
| `log-entry` | — (no `schema` key) | — | `templates/schemas/log-entry.schema.json` | Change log line (.amber/.state/log.jsonl) |
| `rebuild-state` | `sdd-amber/rebuild-state` | 1 | `templates/schemas/rebuild-state.schema.json` | Rebuild run state (.amber/rebuild-state.json) |
| `implement-state` | `sdd-amber/implement-state` | 1 | `templates/schemas/implement-state.schema.json` | Implement run state (.amber/.state/implement-state.json) |
| `rebuild-verdicts` | `sdd-amber/rebuild-verdicts` | 1 | `templates/schemas/rebuild-verdicts.schema.json` | Verdicts of the rebuild verifier (.amber/rebuild-verdicts.json, written by amber-verifier) |

### Output of reading commands

| Name | `schema` value | Version | File | Describes |
|---|---|---|---|---|
| `export` | `sdd-amber/export` | 1 | `templates/schemas/export.schema.json` | Whole blueprint (sdd-amber export --json) |
| `get` | `sdd-amber/get` | 1 | `templates/schemas/get.schema.json` | Resolved reference (sdd-amber get <ref> --json) |
| `audit-coverage` | `sdd-amber/audit-coverage` | 1 | `templates/schemas/audit-coverage.schema.json` | Proven and open requirements (sdd-amber audit coverage --json) |
| `audit-lines` | `sdd-amber/audit-lines` | 1 | `templates/schemas/audit-lines.schema.json` | Coverage of the lines of a wish (sdd-amber audit lines <file> --json) |
| `validate` | `sdd-amber/validate` | 1 | `templates/schemas/validate.schema.json` | Validation result (sdd-amber validate --json) |
| `preflight` | `sdd-amber/preflight` | 1 | `templates/schemas/preflight.schema.json` | Start check of a skill (sdd-amber preflight --skill <name> --json) |
| `detect` | `sdd-amber/detect` | 1 | `templates/schemas/detect.schema.json` | Project detection (sdd-amber detect --json) |
| `decision` | `sdd-amber/decision` | 1 | `templates/schemas/decision.schema.json` | Decision record (sdd-amber decision show --json) |
| `arch-status` | `sdd-amber/arch-status` | 1 | `templates/schemas/arch-status.schema.json` | Output of arch status --json |
| `check-result` | `sdd-amber/check-result` | 1 | `templates/schemas/check-result.schema.json` | Result of a check command (fingerprint, progress, api-diff, golden) |
| `inventory` | `sdd-amber/inventory` | 1 | `templates/schemas/inventory.schema.json` | sdd-amber inventory --json |
| `history-extract` | `sdd-amber/history-extract` | 1 | `templates/schemas/history-extract.schema.json` | sdd-amber history-extract --json |
| `presets-list` | `sdd-amber/presets-list` | 1 | `templates/schemas/presets-list.schema.json` | sdd-amber presets list --json |
| `changelog` | `sdd-amber/changelog` | 1 | `templates/schemas/changelog.schema.json` | sdd-amber changelog --json |
| `migrate` | `sdd-amber/migrate` | 1 | `templates/schemas/migrate.schema.json` | sdd-amber migrate --json |
| `error` | `sdd-amber/error` | 1 | `templates/schemas/error.schema.json` | Error document (any command with --json that fails) |

### Output of acting commands

| Name | `schema` value | Version | File | Describes |
|---|---|---|---|---|
| `command-result` | `sdd-amber/command-result` | 1 | `templates/schemas/command-result.schema.json` | Result of a command that may change files (index, decision new, rules promote, init-blueprint, ...) |
| `run-step` | `sdd-amber/run-step` | 1 | `templates/schemas/run-step.schema.json` | One step of a build run: sdd-amber rebuild next\|advance\|pause\|resume --json (and implement, B09) |
| `presets-install` | `sdd-amber/presets-install` | 1 | `templates/schemas/presets-install.schema.json` | sdd-amber presets install --json |
| `rebuild-config` | `sdd-amber/rebuild-config` | 1 | `templates/schemas/rebuild-config.schema.json` | Rebuild configuration (.amber/rebuild.md as JSON; sdd-amber rebuild config) |
| `rebuild-export` | `sdd-amber/rebuild-export` | 1 | `templates/schemas/rebuild-export.schema.json` | manifest.json of a rebuild export (.amber/rebuild/export/; sdd-amber rebuild export) |
| `rebuild-import-check` | `sdd-amber/rebuild-import-check` | 1 | `templates/schemas/rebuild-import-check.schema.json` | What a rebuild import found: sdd-amber rebuild import --check --json |

### `--answers` files of the skills that ask

| Name | `schema` value | Version | File | Describes |
|---|---|---|---|---|
| `answers-init` | `sdd-amber/answers-init` | 1 | `templates/schemas/answers-init.schema.json` | --answers file of /sdd-amber:init |
| `answers-presets` | `sdd-amber/answers-presets` | 1 | `templates/schemas/answers-presets.schema.json` | --answers file of /sdd-amber:presets |
| `answers-extract` | `sdd-amber/answers-extract` | 1 | `templates/schemas/answers-extract.schema.json` | --answers file of /sdd-amber:extract |
| `answers-resolve` | `sdd-amber/answers-resolve` | 1 | `templates/schemas/answers-resolve.schema.json` | --answers file of /sdd-amber:resolve |
| `answers-release` | `sdd-amber/answers-release` | 1 | `templates/schemas/answers-release.schema.json` | --answers file of /sdd-amber:release |
| `answers-rebuild-import` | `sdd-amber/answers-rebuild-import` | 1 | `templates/schemas/answers-rebuild-import.schema.json` | --answers file of /sdd-amber:rebuild-import and sdd-amber rebuild import |

### Files of other tools and of architecture comparisons (no `schema` key)

| Name | `schema` value | Version | File | Describes |
|---|---|---|---|---|
| `amber` | — (no `schema` key) | — | `templates/schemas/amber.schema.json` | Blueprint settings (.amber/amber.json) |
| `case` | — (no `schema` key) | — | `templates/schemas/case.schema.json` | Golden case (behavior/<area>/examples/<case>/case.json) |
| `preset` | — (no `schema` key) | — | `templates/schemas/preset.schema.json` | Preset descriptor (presets/<name>/preset.json) |
| `variant` | — (no `schema` key) | — | `templates/schemas/variant.schema.json` | Architecture variant (variant-<x>.json) |
| `scores` | — (no `schema` key) | — | `templates/schemas/scores.schema.json` | Judge scores (scores-<n>.json) |
| `metrics` | `sdd-amber/metrics` | 1 | `templates/schemas/metrics.schema.json` | Structural metrics (metrics.json of a comparison) |
| `arch-state` | `sdd-amber/arch-state` | 1 | `templates/schemas/arch-state.schema.json` | State of an architecture comparison (layers/tech/comparisons/A<nnnnn>/state.json) |

The path is relative to the plugin folder (the installed plugin, or the repository root). The schemas for `get`, `export`, `metrics` and `rebuild-config` have no example in the specification; the schema file is their definition (see its `title` and `description` fields).

## Validating a document

The plugin validates with a small built-in validator, so the schemas use only this subset of JSON Schema: `type` (one type name; nullable values use `anyOf` with `{"type": "null"}`), `properties`, `required`, `items`, `enum`, `const`, `additionalProperties`, `anyOf`, `oneOf`, `pattern`, `minimum`, `maximum`, and `format` (ignored). Any standard validator (for example the `jsonschema` package or `ajv`) accepts them. Unknown properties are allowed unless a schema says `additionalProperties: false`.

```sh
sdd-amber status --json > status.json
python -c "import json; from jsonschema import validate; \
  validate(json.load(open('status.json')), json.load(open('<plugin>/templates/schemas/status.schema.json')))"
```

(`jsonschema` is a third-party package and only an example; the plugin itself needs only the Python standard library.) The plugin's own test suite validates every JSON output and every generated file against its schema, and this guide's JSON examples as well.
