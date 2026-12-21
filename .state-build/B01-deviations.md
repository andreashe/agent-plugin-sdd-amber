# B01 proposed decision records (scratch, for block B02 to number from D00042)

Format per item: title; area/layer; context; decision. Areas/layers use the names planned for B02 (areas: init presets extract resolve status review release migrate rebuild-config rebuild architect implement hooks data api integrations; layers: design tech copy operations docs linting). Source: `docs/developer/architecture.md` rows.

## P1 — `agent_type` is plugin-namespaced; use `agent_id` for "inside a subagent"
- Area/layer: hooks / tech
- Context: V2. Docs: for plugin subagents `agent_type` is `sdd-amber:amber-extractor`, not the bare name; no sample payload. `agent_type` is also set in main-thread hook input when the session was started with `claude --agent <name>`; `agent_id` is present only inside a subagent.
- Decision: the guard hook matches `agent_type` on the part after the last `:` and accepts the bare form too. Policies that apply "to subagents" additionally require `agent_id` to be present; a `--agent` main thread with an amber agent type is treated like that agent only if the user started it so (documented, not special-cased).

## P2 — AskUserQuestion limits drive the batching rules
- Area/layer: resolve / design (skills in general)
- Context: V3. 1–4 questions per call, 2–4 options, header ≤ 12 characters, label 1–5 words, free-text "Other" is automatic. Tool is unavailable in subagents, denied under `dontAsk` and `--permission-prompts none`, and in `-p` only offered with a permission host.
- Decision: section 5.0 batching uses exactly these limits. Skills never call `AskUserQuestion` when `--answers <file>` is given or the run is headless; they read the answers file. Questions are never asked from subagents (already the design).

## P3 — Absolute launcher path in agent prompts; exec bit is a user action
- Area/layer: hooks / operations
- Context: V4. `bin/` on the Bash PATH is documented for the Bash tool's shell, not explicitly for subagents or Windows; `${CLAUDE_PLUGIN_ROOT}` is substituted in agent bodies (forward slashes on Windows). The file needs the executable bit; the build never performs git writes.
- Decision: skills use the bare `sdd-amber`; agent prompts use `"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber"`. B10 includes a test that `bin/sdd-amber` starts with a shebang and the final report asks the user to run `git update-index --chmod=+x bin/sdd-amber` before the first commit (and B20 re-checks it).

## P4 — Declare `engines` and a minimum Claude Code version
- Area/layer: data / tech
- Context: V7. `engines` is documented (`"claude-code": ">=<semver>"`, needs 2.1.323+; 2.0.15–2.1.75 reject manifests containing it). `bin/` on PATH since 2.1.91. No introduction version found for other features. Tested with 2.1.353.
- Decision: `plugin.json` gets `"engines": { "claude-code": ">=2.1.323" }`. README and `docs/user/configuration.md` say "developed and tested with 2.1.353, minimum 2.1.323". Raising the floor is a one-line change (open point for the user).

## P5 — Marketplace file for the same repository
- Area/layer: data / tech
- Context: V5. Required `name`, `owner.name`, `plugins[]`; entry `name` + `source`; `"source": "./"` for the repo root; entry name must equal the manifest name; missing marketplace `description` is a warning that fails `--strict`; relative sources need a git-hosted marketplace.
- Decision: `.claude-plugin/marketplace.json` = `{ "name": "sdd-amber-marketplace", "description": "…", "owner": { "name": "<owner>" }, "plugins": [ { "name": "sdd-amber", "source": "./", "description": "…" } ] }`. `claude plugin validate . --strict` must pass on it; `--plugin-dir` remains the documented quick local method; install docs show `claude plugin marketplace add <path-or-owner/repo>` and `claude plugin install sdd-amber@sdd-amber-marketplace`.

## P6 — Keep hook output below 9,000 characters
- Area/layer: hooks / tech
- Context: row 14. Hook context above 10,000 characters is saved to a file and replaced by a path plus a 2,000-character preview that Claude does not open.
- Decision: all hook outputs (SessionStart text, Stop/PostToolUse reasons) are truncated to 9,000 characters with an explicit "… truncated, run `sdd-amber status`" suffix.

## P7 — Stop-block loop protection stays as designed
- Area/layer: hooks / tech
- Context: row 14. The 8-consecutive-block cap resets whenever Claude calls a tool and can be raised through `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`; Stop input also carries `background_tasks` and `session_crons`.
- Decision: no change to section 6.3. The hook relies on `stop_hook_active` and its own counter, not on the platform cap; `background_tasks`/`session_crons` are ignored.

## P8 — Headless invocation and its caveats
- Area/layer: integrations / docs
- Context: V8. Works: `claude -p "/sdd-amber:<skill> <args>" --output-format json` (smoke-tested on 2.1.353). `--bare` skips plugin hooks; `-p` starts in Manual mode; background subagents are waited for max 10 minutes; `result` carries only the last turn's text.
- Decision: the documented invocation is `claude -p "/sdd-amber:<skill> <args>" --output-format json --allowedTools "Bash(sdd-amber *) …" [--permission-mode dontAsk|acceptEdits]` run in the project directory with the plugin enabled (or `--plugin-dir`), never with `--bare`, with `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` for long runs. Controllers check `is_error`, then read `.amber/.state/last-run/<skill>.json`, not `result`.

## P9 — Do not rely on `allowed-tools` across turns
- Area/layer: resolve, rebuild, implement / operations
- Context: row 5. In the main conversation the `allowed-tools` grant clears when the user sends a message after the invoking turn; in auto mode the classifier can still block listed commands.
- Decision: every skill keeps `allowed-tools: Bash(sdd-amber *)`, and `docs/user/configuration.md` recommends the permanent rule `Bash(sdd-amber *)` in `.claude/settings.json`; skills treat a permission refusal of `sdd-amber` as an operator error with a clear message.

## P10 — Explicit `setting_sources=["project"]` in the AgentCore example
- Area/layer: integrations / tech
- Context: V9b. Omitted `setting_sources` already loads user, project and local; user-level and managed settings can leak host configuration.
- Decision: `actions.py` passes `setting_sources=["project"]`, `disallowed_tools` for network tools and git writes, and `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`; it verifies `sdd-amber` in the SDK init message and fails the request otherwise.

## P11 — AgentCore container facts
- Area/layer: integrations / operations
- Context: V9c, V9e, V9f, V9g. SDK needs Python ≥ 3.10 and bundles the CLI; AgentCore: port 8080, `/invocations`, `/ping`, ARM64 by default, session IDs 33–256 characters, request limit 15 min, session limit 8 h, idle 15 min, `HealthyBusy` through `add_async_task`; entrypoint must not block.
- Decision: Dockerfile on Python 3.10+, built for `linux/arm64`, no separate Claude Code install; `client.py` uses UUID session IDs (36 characters); `agent.py` runs skill actions in a thread/async task registered with `add_async_task`/`complete_async_task`; skill actions must be resumable because a session ends after 8 hours; README uses the `agentcore` CLI and notes the starter toolkit.

## P12 — Pin Bedrock models in the AgentCore example
- Area/layer: integrations / operations
- Context: V9d. Unpinned aliases resolve to Claude Code defaults (opus → Opus 5.5, sonnet → Sonnet 4.5, haiku → Haiku 4.5).
- Decision: example sets `CLAUDE_CODE_USE_BEDROCK=1`, `AWS_REGION`, and `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU}_MODEL` from build arguments/environment; the request field `model` accepts only the aliases `sonnet|opus|haiku`.

## P13 — History extraction finds transcripts by hook `transcript_path` or session ID
- Area/layer: extract / tech
- Context: V6. Encoding is documented (non-alphanumeric → `-`, over 200 characters truncated plus hash), entry format explicitly internal.
- Decision: `history-extract` accepts an explicit transcript path (from a hook's `transcript_path` or the user) first, then searches `*/<session-id>.jsonl` under `${CLAUDE_CONFIG_DIR:-~/.claude}/projects/`, then falls back to the documented encoding of the project path. Parsing stays defensive (unknown records skipped, no assumption about field names).

## P14 — Hooks are shell-form with a quoted absolute launcher path
- Area/layer: hooks / operations
- Context: row 15. Windows hooks run in Git Bash (forward-slash plugin root) or PowerShell; exec form needs a real `.exe`, so `sdd-amber.cmd` cannot be used there; in PowerShell a command that begins with a quoted string is a parse error (non-blocking, never exit 2).
- Decision: `hooks/hooks.json` uses `"command": "\"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber\" hook <name>"` without `args`, no `shell` field. Native Windows without Git Bash stays unsupported and silently harmless (non-blocking error).

## P15 — Claude Code only: plugin with `bin/` does not install on claude.ai or Cowork
- Area/layer: docs / docs
- Context: V4/row 1. "claude.ai and Cowork don't install a plugin that has a top-level `bin/` directory."
- Decision: README and `docs/user/*` state that the plugin targets the Claude Code CLI, IDE extensions and Agent SDK, not claude.ai/Cowork. `claude plugin validate` shows a note (not a warning) for `bin/`, so `--strict` still passes.
