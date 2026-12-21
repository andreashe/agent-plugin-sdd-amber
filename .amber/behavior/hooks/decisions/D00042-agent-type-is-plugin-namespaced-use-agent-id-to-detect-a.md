# D00042 – `agent_type` is plugin-namespaced; use `agent_id` to detect a subagent

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: hooks-49

## Context
Verified in B01 (V2): for plugin subagents the hook input's `agent_type` is the plugin-scoped identifier such as `sdd-amber:amber-extractor`, not the bare name. `agent_type` is also set in main-thread hook input when the session was started with `claude --agent <name>`; `agent_id` is present only inside a subagent.

## Decision
The guard matches `agent_type` on the part after the last `:` and also accepts the bare form. Policies that apply to subagents additionally require `agent_id` to be present. A `--agent` main thread with an amber agent type is treated like that agent only if the user started the session that way; this is documented, not special-cased.

## Consequences
The guard needs no assumption about the exact payload shape beyond these two fields.

## Alternatives considered
- Match only the bare name – rejected: the documented value is namespaced.
- Match only the namespaced form – rejected: the specification demands that both forms work (section 0.2, V2).
