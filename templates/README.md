# Templates

Files the CLI copies or fills. Nothing here is a blueprint: the folder `blueprint/` is deliberately not named `.amber`.

- `blueprint/` — skeleton of `.amber/` for `sdd-amber init-blueprint`. Copied as is, except `behavior/overview.md` and `README.md`, which contain placeholders (below). The managed block of `blueprint/README.md` must stay identical to the one in the plugin's own `.amber/README.md`.
- `records/` — one template per record the CLI creates, filled by simple substitution.
- `schemas/` — JSON Schemas, see `schemas/README.md`.

## Placeholders

`{name}` (lowercase letters, digits, underscore) is replaced by the CLI with the value for that name; every other brace stays. A placeholder that has no value is replaced by an empty string; a line that then consists only of whitespace and was a lone placeholder line is removed. Row placeholders (`..._rows`) stand for complete Markdown table rows, each ending with a newline.

| Template | Placeholders |
|---|---|
| `blueprint/README.md` | `{areas_and_layers}` (generated block; rewritten by `sdd-amber index`) |
| `blueprint/behavior/overview.md` | `{project_name}`, `{what_and_why}`, `{area_rows}` (rows built from `records/overview-row.md`) |
| `records/decision.md` | `{id}`, `{title}`, `{status}`, `{date}`, `{origin}`, `{supersedes}`, `{rules}`, `{context}`, `{decision}`, `{consequences}`, `{alternatives}` |
| `records/decisions-index.md` | none; the CLI appends one row per decision |
| `records/spec-area.md`, `records/spec-layer.md` | `{id}`, `{title}`, `{purpose}`, `{out_of_scope}` |
| `records/overview-row.md` | `{id}`, `{description}`, `{keywords}` |
| `records/inbox-header.md` | `{source}`, `{date}`, `{kind}`, `{areas}` |
| `records/questions.md` | `{date}`, `{areas}` |
| `records/event-feature.md` (kinds `feature`, `feature-change`) | `{id}`, `{title}`, `{kind}`, `{date}`, `{source}`, `{areas}`, `{rules}`, `{decisions}`, `{relates}`, `{summary}`, `{business_reason}`, `{requirement_rows}`, `{readiness}`, `{derived_rule_rows}`, `{assumptions}` |
| `records/event-baseline.md` | `{id}`, `{title}`, `{date}`, `{source}`, `{areas}`, `{rules}`, `{decisions}`, `{summary}`, `{derived_rule_rows}` |
| `records/event-architecture.md` | `{id}`, `{title}`, `{date}`, `{source}`, `{areas}`, `{rules}`, `{decisions}`, `{comparison}`, `{relates}`, `{question}`, `{result_rows}`, `{why}`, `{comparison_link}`, `{decision_link}` |
| `records/event-rebuild.md` | `{id}`, `{title}`, `{date}`, `{source}`, `{areas}`, `{decisions}`, `{comparison}`, `{summary}`, `{layer_lines}`, `{model_lines}`, `{verification_result}`, `{report_path}` |
| `records/brief.md` | `{id}` (comparison ID), `{topic}`, `{areas}`, `{trigger}`, `{date}`, `{problem}`, `{rules_in_scope}`, `{constraints}`, `{scenario_rows}` |
| `records/rebuild.md` | `{created}`, `{format_version}`, `{source_version}`, `{layer_lines}`, `{model_architect}`, `{model_judge}`, `{model_tests}`, `{model_implement}`, `{model_verify}`, `{model_review}`, `{source}`, `{old_code}`, `{target}`, `{pause_after_architect}`, `{review_at_end}`, `{shortcuts}`, `{inbox_override}`, `{build_order}` |

Headings use the en dash (`# D00003 – Title`). Layer lines of `rebuild.md` look like `layers/design:     keep`.

## Rendered standard files

The `spec.md` files under `blueprint/` are `records/spec-area.md` (areas `data`, `api`, `integrations`) and `records/spec-layer.md` (the six layers) rendered with the default purposes and `{out_of_scope}` = `None.`. A layer whose `spec.md` is identical to this rendering counts as empty for `presets` (section 5.2).
