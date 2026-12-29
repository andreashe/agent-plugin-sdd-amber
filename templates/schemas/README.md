# JSON Schemas

One JSON Schema (draft 2020-12) per JSON document and per `--json` output of `sdd-amber`, plus the `--answers` file of every skill that asks questions. `$id` is `sdd-amber/<name>`; the file is `<name>.schema.json`.

The CLI is stdlib-only and validates with a small built-in validator. The schemas therefore use only this subset: `type` (a single type name; nullable values use `anyOf` with `{"type":"null"}`), `properties`, `required`, `items`, `enum`, `const`, `additionalProperties` (`false` or a schema, used for maps), `anyOf`, `oneOf`, `pattern`, `minimum`, `maximum`, and `format` (ignored). No `$ref` is used today; the validator should still accept `$ref` into `$defs`. Unknown properties are allowed unless a schema says `additionalProperties: false`, because fields are only added within a `schemaVersion`.

Documents that carry `schema` and `schemaVersion` require them with `const` values. Model-written files (`variant`, `scores`) and files of other tools (`case`, `preset`, `amber`) and the change-log line (`log-entry`) do not carry them.

| Schema | Document |
|---|---|
| `status` | `.amber/status.json`, `sdd-amber status --json` |
| `inbox-status` | `.amber/inbox/status.json`, `sdd-amber inbox status --json` |
| `request` | `.amber/inbox/request.json` (questions, answers and new requests for other systems) |
| `notification` | the message to every notification target |
| `notify-state` | `.amber/.state/notify.json` |
| `audit-index` | `.amber/audit/index.json`, `sdd-amber audit status --json` |
| `evidence` | `.amber/audit/evidence.json` |
| `audit-coverage` | `sdd-amber audit coverage --json` |
| `audit-lines` | `sdd-amber audit lines <file> --json` |
| `export` | `sdd-amber export --json` |
| `get` | `sdd-amber get <ref> --json` |
| `rebuild-config` | `.amber/rebuild.md` as JSON, `sdd-amber rebuild config` |
| `rebuild-state` | `.amber/rebuild-state.json` |
| `implement-state` | `.amber/.state/implement-state.json` |
| `progress` | `.amber/progress.json`, `sdd-amber rebuild status --json` (plus `stalled`) |
| `run-step` | `sdd-amber rebuild next\|advance\|pause\|resume --json` (and the `implement` loop) |
| `rebuild-verdicts` | `.amber/rebuild-verdicts.json` (written by `amber-verifier`) |
| `rebuild-export` | `manifest.json` in `.amber/rebuild/export/` (`sdd-amber rebuild export`) |
| `rebuild-import-check` | `sdd-amber rebuild import --check --json` |
| `last-run` | `.amber/.state/last-run/<skill>.json` |
| `log-entry` | one line of `.amber/.state/log.jsonl` |
| `error` | the error document of any failing `--json` command |
| `variant` | `variant-<x>.json` of an architecture comparison |
| `metrics` | `metrics.json` of a comparison |
| `scores` | `scores-<n>.json` of a comparison |
| `arch-state` | `state.json` of a comparison (`layers/tech/comparisons/A<nnnnn>/`) |
| `arch-status` | `sdd-amber arch status [<id>] --json` |
| `case` | golden `case.json` |
| `preset` | `presets/<name>/preset.json` |
| `amber` | `.amber/amber.json` |
| `validate` | `sdd-amber validate --json` |
| `command-result` | `--json` of commands that change files (`index`, `decision new\|renumber`, `rules promote`, `init-blueprint`, `area add`, `layer add`, `inventory --mark`, `fingerprint --store`, `progress --generate`, `lock-tests`, `changelog --apply`, `arch new\|metrics\|score\|record` with the extra keys `comparison` and `next`, `rebuild export` with `folder`, `path`, `aspects`, `openInbox` (or `stop` and `errors`), `rebuild import` with `layers`, `reset`, `cleared`, `backup`, `defaults`, `openInbox`, `next`, `rebuild clean`) |
| `check-result` | `sdd-amber fingerprint --verify`, `progress` (all modes except `--generate`), `api-diff`, `golden` (`result` pass, fail or unverified; exit 0, 1, 3) |
| `inventory` | `sdd-amber inventory [--summary] [--area]` |
| `history-extract` | `sdd-amber history-extract` |
| `presets-list` | `sdd-amber presets list` |
| `presets-install` | `sdd-amber presets install <name>` |
| `changelog` | `sdd-amber changelog` (without `--apply`) |
| `migrate` | `sdd-amber migrate [--dry-run]` |
| `detect` | `sdd-amber detect --json` |
| `decision` | `sdd-amber decision show --json` |
| `preflight` | `sdd-amber preflight --skill <name> --json` |
| `answers-init` | `--answers` of `/sdd-amber:init` |
| `answers-presets` | `--answers` of `/sdd-amber:presets` |
| `answers-extract` | `--answers` of `/sdd-amber:extract` |
| `answers-resolve` | `--answers` of `/sdd-amber:resolve` |
| `answers-release` | `--answers` of `/sdd-amber:release` |
| `answers-rebuild-import` | `--answers` of `/sdd-amber:rebuild-import` |

Notes: `metrics`, `get`, `export` and `rebuild-config` have no example in the specification; their structure is defined here (see their `title`s) and documented in `docs/integration/schemas.md`.
