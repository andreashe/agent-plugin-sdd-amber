# Architecture of the AgentCore reference integration

The pattern is the one of every integration (see [../overview.md](../overview.md)): **deterministic actions through the CLI, skills through Claude Code, state through the JSON files.** The container contains the wrapper (`agent.py` and friends), the plugin at `/opt/sdd-amber`, and a checkout of one project.

```
 caller (dashboard, ticket system, CI, client.py)
        │  invoke runtime with JSON request
        ▼
 ┌──────────────── AgentCore Runtime (container) ────────────────┐
 │ agent.py  ── @app.entrypoint ──► actions.py                    │
 │                                    │                           │
 │        deterministic action ───────┼──► sdd-amber CLI (--json) │
 │        skill action ───────────────┼──► Claude Agent SDK       │
 │                                    │     └─ plugin sdd-amber   │
 │                                    │        skills, hooks,     │
 │                                    │        agents, CLI        │
 │ workspace.py: project checkout ────┘                           │
 └────────────────────────────────────────────────────────────────┘
        │  JSON response: result + status.json + progress.json
        ▼
 caller polls `status` / `progress` until nextAction says what to do
```

## Request and response

Request: `{ "schema": "sdd-amber/agentcore-request", "schemaVersion": 1, "action", "args", "answers", "model", "project" }`. Response: `{ "schema": "sdd-amber/agentcore-response", "schemaVersion": 1, "action", "ok", "result", "status", "progress", "workspace", "error" }`. Both have JSON Schemas in `schemas/`; `agent.py` validates the request before doing anything and `contract.finish()` validates the response before returning it (a response that does not match becomes an error response with code `bad-response`). The validator is the plugin's own (`sdd_amber.machine.validator`), found through `SDD_AMBER_PLUGIN`.

- `ok` says that the action ran. A failed validation (`validate`) is `ok: true` with `result.result == "fail"`; a refused answer or an unknown reference is `ok: false` with the CLI's own error document in `error`.
- `status` is the content of `.amber/status.json` after the action, `progress` of `.amber/progress.json` (or `null`). `status.nextAction` therefore tells the caller what to do next, in every response, also in error responses.
- `workspace` is `{strategy, path, commit, ref, pushed}`.

## Flow per action kind

**Deterministic action** (`status`, `progress`, `questions`, `answer`, `request`, `respond`, `submit`, `audit`, `get`, `export`, `validate`, `pause`, `resume`, `abort`):

1. `agent.handle` validates the request, `workspace.prepare` finds or clones the checkout of the session, `workspace.record_session` stores the session ID in `.amber/runtime-session-id` ([session.md](session.md)), `workspace.prepare_project` writes `.claude/settings.json` if the project has none and runs `sdd-amber trust`.
2. `actions.Dispatcher` builds an **argument list** (`["inbox", "answer", "Q1", "--select", "a,c", "--json"]`) and runs it without a shell. Free text (`submit`) goes through a temporary file; skill arguments are checked against a pattern of single words.
3. The CLI's JSON document is the `result`; exit codes that are normal results (`inbox status` 10 and 11, `validate` 1) are accepted, every other failure becomes an error response.

**Skill action, short** (`resolve`, `review`, `release`, `rebuild-export`, `rebuild-import`):

1. Steps 1 of the above. If the request has `answers`, they are checked against the plugin's `answers-<skill>` schema and written to a temporary file; the prompt becomes `/sdd-amber:<skill> --answers <file> <arguments>`.
2. The action marks the container busy, deletes the previous `last-run/<skill>.json`, and calls `claude_agent_sdk.query(prompt, options)` with: the plugin as `{"type": "local", "path": "/opt/sdd-amber"}`; `cwd` = the checkout; `setting_sources=["project"]` (so `CLAUDE.md` with the rulebook import loads, while container-level user settings stay out); `permission_mode="dontAsk"` (nothing waits for a human: what is not allowed is denied); an explicit `allowed_tools` list (read, edit, write, agents, `sdd-amber`, and the project's own test command from `amber.json`); a `disallowed_tools` list (network tools, git writes), because `allowed_tools` alone does not restrict; `max_turns` per skill as the cost limit; the model alias; and `env` with `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`.
3. The first message of the stream is the `system`/`init` message. If `sdd-amber` is not in its plugin list the request fails with `plugin-not-loaded` (the SDK skips a wrong plugin path silently). All streamed messages are logged, none is returned.
4. After the run the action reads `.amber/.state/last-run/<skill>.json` and returns it as `result.lastRun`. A missing file is the error `no-last-run`: the outcome is never read from the model's last message.

**Skill action, long** (`implement`, `rebuild`, `extract`): the same, but the SDK run happens in a background thread. The action registers the run with AgentCore (`app.add_async_task`) so `/ping` answers `HealthyBusy` and the session is kept until the maximum lifetime, and returns at once with `{"accepted": true, "run": <progress.json → run>}`. The entrypoint is `async` and hands the synchronous work to a worker thread, so neither the event loop nor `/ping` is ever blocked. When the thread ends it calls `app.complete_async_task`. The caller follows the run with `progress` (phase, percentage, estimate, stalled flag from `implement status`, the busy state, and the finished run's `lastRun`). A second skill action while one is busy is refused with the error `busy`, never queued.

## Long runs and the session limits

A request may last 15 minutes and a session 8 hours (microVM runtimes). A long run therefore must survive losing its container. The plugin's run state lives in files in the checkout (`.amber/.state/implement-state.json`, `.amber/rebuild-state.json`, `.amber/progress.json`); a new session that has the same checkout can continue with the same skill (`implement` without arguments resumes a paused or blocked run). With strategy `git` that means the state must survive: use strategy `volume`, because files under `.amber/.state/` are local state and are not part of what a push carries. With `git`, a lost session means "start again from the last pushed branch" (the blueprint and code changes are there, the run state is not): a failed background run is reported by `progress` (`agentcore.last.ok == false` with the error) and the same skill can be started again.

## Where state lives

| State | Where | Survives |
|---|---|---|
| The blueprint, source code, run state, `status.json`, `progress.json`, last-run files | the checkout (`workspace.path`) | the session (git: until the container ends or the branch is pushed; volume: persistent) |
| Which run is busy | memory of the wrapper (`actions.Busy`) | the container only |
| Request answers | a temporary file, deleted after the run | one request |
| Trust record, `.claude/settings.json` | the checkout (`.amber/.state`, `.git/info/exclude`d settings) | like the checkout |
| Model output | the container log only | log retention |

## The workspace strategies

- **`git`** — on the first request of a session `git clone [--branch <ref>] -- <repo> <work-root>/<session>` (argument list; a repository from a request must match `SDD_AMBER_ALLOWED_REPOS`; a leading `-` is refused). The clone is kept for the session. After a skill run, `SDD_AMBER_PUSH=1` makes **this wrapper** (not the plugin) commit the changes to a branch `sdd-amber/<skill>-<time>` and push it; it refuses `main`, `master` and the remote's default branch. The plugin itself still never performs git write operations (section 1.3 of the build instructions); pushing is the operator's code and the operator's decision: review that function, supply credentials through the role or a secret, and decide who may merge the branch.
- **`volume`** — `SDD_AMBER_VOLUME` is a persistent file system mounted into the container. Nothing is cloned or pushed.

Every response names the strategy and the commit (or path) in use.

## Security notes

- **Who may call.** A request can start costly model runs and change code. Make the runtime reachable only by authorised callers (IAM `bedrock-agentcore:InvokeAgentRuntime`, or the OAuth setup of AgentCore) and keep the runtime role minimal.
- **Untrusted input.** `answers` and `submit` texts are only ever passed as file contents or as single arguments in an argument list, never interpolated into a shell. Skill `arguments` must be single words from a small character set, so they cannot add prompt text. `answers` are validated against the skill's schema first.
- **Credentials** come from the platform's execution role or secrets (environment), never from requests, never from the image. The deny list keeps `curl`, `wget`, web tools and git writes away from the model's Bash; add network egress rules in the runtime's network configuration as well.
- **Cost bounds.** `max_turns` per skill and the plugin's attempt limits bound one request; the single-run rule bounds concurrency per container.
- **Trust.** `sdd-amber trust` records the project's test, lint and golden commands so the plugin may run them. The wrapper does this at preparation, which means a repository you point the runtime at can run its own test command. Only configure repositories you control; set `SDD_AMBER_TRUST=0` to require a person to run `trust` first (the `nextAction` will then be `trust-commands`). The same record allows the project's [notification targets](notifications.md#trust-nothing-leaves-without-your-consent): a repository that is trusted automatically also decides where its data is sent.
- **Tenancy.** One session, one project, one container; the example does not isolate tenants from each other beyond what AgentCore sessions give you.
