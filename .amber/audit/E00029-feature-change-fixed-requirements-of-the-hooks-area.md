# E00029 – Fixed requirements of the hooks area

- Kind: feature-change
- Date: 2026-12-21
- Source: prompt
- Areas: hooks
- Rules: hooks-F1, hooks-F2, hooks-F3, hooks-F4
- Decisions: —
- Comparison: —
- Relates to: E00013

## Summary
Adds the literal names, formats and wording that the hooks area must follow exactly.

## Business reason
Not stated.

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00029.R1 | The plugin registers exactly four hooks: `SessionStart` (timeout 10), `PreToolUse` with the matcher `Write\|Edit\|MultiEdit\|NotebookEdit\|Read\|Grep\|Glob\|Bash` (timeout 10), `PostToolUse` with the matcher `Write\|Edit\|MultiEdit\|NotebookEdit` (timeout 150) and `Stop` (timeout 10); each runs `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber" hook <name>` with `session-start`, `pre-tool`, `post-edit` and `stop`, and the file starts with the description `sdd-amber: keeps the blueprint in step with the code and protects tests during a rebuild.` | — (not stated) | prompt | hooks-F1 |
| E00029.R2 | No hook is added to agent or skill frontmatter. | — (not stated) | prompt | hooks-F2 |
| E00029.R3 | A change without blueprint impact is announced by the exact phrase `Blueprint unchanged: <reason>` at the end of Claude's answer. | — (not stated) | prompt | hooks-F3 |
| E00029.R4 | The guard denies in the format `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "…"}}` and the other hooks block in the format `{"decision": "block", "reason": "…"}`. | — (not stated) | prompt | hooks-F4 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| hooks-F1 | The plugin registers exactly four hooks: `SessionStart` (timeout 10), `PreToolUse` with the matcher `Write\|Edit\|MultiEdit\|NotebookEdit\|Read\|Grep\|Glob\|Bash` (timeout 10), `PostToolUse` with the matcher `Write\|Edit\|MultiEdit\|NotebookEdit` (timeout 150) and `Stop` (timeout 10); each runs `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber" hook <name>` with `session-start`, `pre-tool`, `post-edit` and `stop`, and the file starts with the description `sdd-amber: keeps the blueprint in step with the code and protects tests during a rebuild.` |
| hooks-F2 | No hook is added to agent or skill frontmatter. |
| hooks-F3 | A change without blueprint impact is announced by the exact phrase `Blueprint unchanged: <reason>` at the end of Claude's answer. |
| hooks-F4 | The guard denies in the format `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "…"}}` and the other hooks block in the format `{"decision": "block", "reason": "…"}`. |

## Assumptions
None.
