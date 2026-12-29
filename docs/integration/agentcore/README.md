# Running sdd-amber on Amazon Bedrock AgentCore (reference integration)

**Why the Claude Agent SDK and not the plain Anthropic SDK?** The plain Anthropic SDK talks to the Messages API: it knows nothing about Claude Code, plugins, skills, hooks or subagents, so it cannot run `/sdd-amber:resolve`. The **Claude Agent SDK** runs the Claude Code engine inside your program: it loads the sdd-amber plugin from a local path, runs a skill when you send it as a prompt (`/sdd-amber:<skill> <args>`), and executes the plugin's hooks and agents exactly as in an interactive session. This example wraps that in a hosted agent: a caller sends one JSON request, the container runs either a deterministic `sdd-amber` command (no model, free) or a skill (with a model), and answers with one JSON response that always contains the project's `status.json` and its `nextAction`.

This is an example to copy and adapt, not part of the plugin's runtime. It follows the pattern of [section 8.6](../overview.md): deterministic actions through the CLI, skills through Claude Code, state through the JSON files. See [architecture.md](architecture.md) for the diagram, the flow per action and the security notes.

## Pages

| Page | Read it to |
|---|---|
| [notifications.md](notifications.md) | push status, progress and more to SQS, Kinesis, Amazon MQ or a REST endpoint |
| [questions-and-answers.md](questions-and-answers.md) | show the plugin's questions in a front end and send the answers back |
| [session.md](session.md) | understand `runtimeSessionId`, and end a session from outside |
| [architecture.md](architecture.md) | see the flow per action and the security notes |

## The code

The code is in [examples/agentcore/](../../../examples/agentcore/) in the plugin's repository.

| File | Purpose |
|---|---|
| `agent.py` | AgentCore entrypoint (`BedrockAgentCoreApp`, `@app.entrypoint`), under 100 lines |
| `actions.py` | one function per action; skill runs through `claude_agent_sdk.query()` |
| `workspace.py` | where the project lives (`git` clone per session, or a mounted `volume`) |
| `contract.py` | builds and validates requests and responses with the plugin's own validator |
| `exchange.py` | writes answers of a front end into `request.json` |
| `client.py` | a caller using boto3; doubles as the end-to-end test script |
| `settings.json` | unattended permission rules, copied into the project's `.claude/` if it has none |
| `schemas/` | `agentcore-request.schema.json`, `agentcore-response.schema.json` |
| `Dockerfile`, `requirements.txt` | the image (ARM64, Python 3.12, non-root) |
| `tests/` | offline tests (no AWS, no model, no network, no installed SDK) |

## Prerequisites

- An AWS account with **Amazon Bedrock AgentCore** and **Claude access in Amazon Bedrock** enabled in your region (or, instead of Bedrock, an Anthropic API key delivered as a secret: then drop `CLAUDE_CODE_USE_BEDROCK` from the Dockerfile and set `ANTHROPIC_API_KEY` in the runtime's environment).
- Docker with `buildx` (the image is `linux/arm64`; AgentCore runs ARM64 by default), or the AgentCore toolkit (`agentcore` CLI), which builds and deploys for you.
- An execution role for the runtime with `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream`, `bedrock:ListInferenceProfiles` and `bedrock:GetInferenceProfile`, and ECR pull rights. The caller needs `bedrock-agentcore:InvokeAgentRuntime`.
- A git repository with a `.amber/` blueprint (for a first try: a copy of `examples/club-manager` pushed to a repository the runtime can read).
- Python 3.10 or newer where you run `client.py` and the tests (the plugin itself needs only 3.9).

## Step by step

All paths are relative to the plugin's repository root.

**1. Build.**

```sh
docker buildx build --platform linux/arm64 -f examples/agentcore/Dockerfile \
    --build-arg TOOLCHAIN_PACKAGES="nodejs npm" -t sdd-amber-agent .
```

`TOOLCHAIN_PACKAGES` holds the apt packages your project's own tests need (the example project needs none). The build copies the plugin to `/opt/sdd-amber` and fails if `plugin.json` is not the version in `SDD_AMBER_VERSION`.

**2. Test locally, without AWS.**

```sh
PYTHONPATH=scripts python -m unittest discover -s examples/agentcore/tests
```

These tests use a fake SDK, a copy of `examples/club-manager` and a local bare git repository. They also run as part of `python tests/run.py`. To start the real container locally (needs Bedrock credentials in your shell; never bake them into the image):

```sh
docker run --rm -p 8080:8080 --platform linux/arm64 \
  -e AWS_REGION=us-east-1 -e AWS_ACCESS_KEY_ID -e AWS_SECRET_ACCESS_KEY -e AWS_SESSION_TOKEN \
  -e SDD_AMBER_REPO=https://example.com/you/club.git \
  -e ANTHROPIC_DEFAULT_SONNET_MODEL=<sonnet inference profile> \
  -e ANTHROPIC_DEFAULT_OPUS_MODEL=<opus inference profile> \
  -e ANTHROPIC_DEFAULT_HAIKU_MODEL=<haiku inference profile> \
  sdd-amber-agent
curl localhost:8080/ping        # {"status": "Healthy"}
curl -X POST localhost:8080/invocations -H 'Content-Type: application/json' \
  -d '{"schema":"sdd-amber/agentcore-request","schemaVersion":1,"action":"status","args":{}}'
```

**3. Deploy.** Push the image to ECR and create the runtime from it (console, `aws bedrock-agentcore-control create-agent-runtime`, or `agentcore deploy`; the exact flags change, so follow the current AWS guide linked below). Set the environment variables of the table that follows, and consider `lifecycleConfiguration` (idle timeout, maximum lifetime).

| Variable | Meaning | Default |
|---|---|---|
| `SDD_AMBER_REPO` | repository cloned for a session (strategy `git`) | none |
| `SDD_AMBER_REF` | branch or tag to clone | repository default |
| `SDD_AMBER_ALLOWED_REPOS` | comma-separated prefixes a request's `project.repo` may use | none (requests cannot choose a repository) |
| `SDD_AMBER_WORKSPACE` | `git` or `volume` | `git` |
| `SDD_AMBER_WORK_ROOT` / `SDD_AMBER_VOLUME` | clone directory / mounted file system | `/workspace` / `/mnt/workspace` |
| `SDD_AMBER_PUSH` | `1` = commit results to a run branch `sdd-amber/<skill>-<time>` and push it | off |
| `SDD_AMBER_TRUST` | `1` = run `sdd-amber trust` when a workspace is prepared | `1` |
| `SDD_AMBER_MODEL` | model alias when a request names none | `sonnet` |
| `ANTHROPIC_DEFAULT_{SONNET,OPUS,HAIKU}_MODEL` | pins the Bedrock model behind each alias | Claude Code's defaults |
| `AGENT_ENV` | set to `agentcore` in the image; conditions of [notifications](notifications.md) use it | `agentcore` |
| `AWS_REGION` | Bedrock region | `us-east-1` |

**4. Invoke.** The session ID is the unit of state: the same ID reaches the same container and the same checkout.

```sh
pip install boto3
python examples/agentcore/client.py --arn <runtime-arn> --session <uuid> submit "Members may pause their membership for up to three months"
python examples/agentcore/client.py --arn <runtime-arn> --session <uuid> resolve
python examples/agentcore/client.py --arn <runtime-arn> --session <uuid> questions     # shows the questions, asks for answers
python examples/agentcore/client.py --arn <runtime-arn> --session <uuid> resolve       # again, with the answers in the inbox
python examples/agentcore/client.py --arn <runtime-arn> --session <uuid> implement     # starts the run, polls progress to the end
```

Each call prints the response's `nextAction`; follow it. The raw request is plain JSON: `{"schema": "sdd-amber/agentcore-request", "schemaVersion": 1, "action": "resolve", "args": {"arguments": ["--area", "members"]}, "answers": null, "model": "sonnet", "project": null}`.

### Actions

| Action | Kind | `args` | What it does |
|---|---|---|---|
| `status` | CLI | — | `sdd-amber status --json --write` |
| `progress` | CLI | — | `implement status --json` (or `rebuild status`), the busy state of this container, the last result |
| `questions` | CLI | — | `inbox status --json`: state, `nextAction`, questions |
| `answer` | CLI | `answers`: list of `{question, keys` \| `text` \| `other` \| `none` \| `skip` \| `drop` \| `clear}` | `inbox answer`, several questions at once, multi-select with several keys |
| `request` | CLI | — | the content of `request.json`; needs `inbox.requestJson` in `amber.json` |
| `respond` | CLI | `answers`: object by question ID, `requests`: list of `{text, areas}` | writes them into `request.json`, then `inbox take-requests` ([questions-and-answers.md](questions-and-answers.md)) |
| `submit` | CLI | `text`, optional `kind` (`note`/`feature`), `areas` | `inbox add --file <temp> --source agentcore` |
| `audit` | CLI | optional `feature`, `open` | `audit status --json` |
| `get` | CLI | `ref` such as `rule:fees-7` | `get <ref> --json` |
| `export` / `validate` | CLI | — | `export --json` / `validate --json` (a failing validation is a normal result) |
| `pause` / `resume` / `abort` | CLI | `run`: `implement` or `rebuild` (`abort`: `implement` only) | run control |
| `resolve`, `review`, `release`, `rebuild-export`, `rebuild-import` | skill | `arguments`: list of single words; request `answers` for `resolve`, `release`, `rebuild-import` | runs the skill and waits (inside the 15-minute request limit) |
| `implement`, `rebuild`, `extract` | skill, long | same | starts a background run, returns `{"accepted": true, "run": …}`; follow with `progress` |

`init`, `presets` and `architect` are not offered: a person sets a project up once, and `rebuild` runs the architecture comparison itself.

**`submit` and the source name.** `inbox add --source agentcore` is accepted: the note file is named `agentcore-<date>-<n>.md` and its text starts with `From: agentcore`. `agentcore` is not one of the sources the plugin's inbox format knows, so the header says `source: external` (decision D00063). That is the intended behaviour for outside systems.

## Costs and limits

- **Deterministic actions cost nothing** beyond the container's compute time; they never call a model.
- **Skill actions cost model tokens.** One request is bounded by `max_turns` per skill (`MAX_TURNS` in `actions.py`: for example 80 for `resolve`, 400 for `implement`) and by the plugin's own attempt limits. Choose the model with `model` (`sonnet`, `opus`, `haiku`) in the request; the alias is mapped to the pinned Bedrock model through `ANTHROPIC_DEFAULT_*_MODEL`. The response's `result.sdk` reports turns and `costUsd`.
- **Request and session limits (AgentCore):** a synchronous request lasts at most 15 minutes; a session at most 8 hours (microVM runtimes); the idle timeout is 15 minutes by default. Long runs therefore start in the background and report busy through `add_async_task` so the session stays alive, but when a session ends, the container and its clone are gone. Skills are written to resume from the state files: after a lost session, start the same skill again (`implement` without arguments resumes its run) with `SDD_AMBER_PUSH=1` so progress is also on a run branch.
- A request's payload may be up to 100 MB; session IDs must have 33 to 256 characters (`client.py` uses UUIDs).
- Cold start: the first request of a session clones the repository and records trust; later requests reuse the checkout.
- One skill run per container at a time. A second skill action while one runs is refused with the error code `busy`.

## Not covered

- Multi-tenant isolation: one runtime session serves one project. Do not let untrusted tenants share a role or a runtime.
- Secrets management beyond environment variables and the execution role (no Secrets Manager integration, no per-tenant credentials, no deploy key handling for private repositories).
- Pull request creation, merging, and any policy about which run branches to keep.
- Streaming of model output to the caller (it is logged only).
- Observability beyond the container's log output.
- Authentication and authorisation of callers: configure it in AgentCore (IAM or OAuth) before exposing the runtime.

## Verified on 2026-12-21

Checked against the current documentation with Claude Code 2.1.353. `CC` = https://code.claude.com/docs/en, `AWS` = https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide. "Differs" means different from the assumption in section 11.1 of the build instructions.

| V9 item | Verified value | URL | Differs from 11.1? |
|---|---|---|---|
| Option `plugins` | `ClaudeAgentOptions(plugins=[{"type": "local", "path": "/opt/sdd-amber"}])`; `type` must be `"local"` (only value); relative paths resolve against `cwd`, `~` is not expanded, a nonexistent path is skipped silently (check `plugins` and `plugin_errors` in the `system`/`init` message). Plugin skills are started by the prompt `/sdd-amber:<skill> <args>`. | CC/agent-sdk/plugins, CC/agent-sdk/python | No. Add: verify the init message before running. |
| Options `cwd`, `permission_mode`, `allowed_tools`, `max_turns`, `model` | All exist. `permission_mode`: `default`, `acceptEdits`, `plan`, `dontAsk`, `bypassPermissions`, `auto`. `allowed_tools` pre-approves, "does not restrict Claude to only these tools"; use `disallowed_tools` to deny or hide tools. `max_turns: int \| None`. `model`: alias or full model name. Result: `ResultMessage` with `subtype` (`success`, `error_during_execution`, `error_max_turns`, `error_max_budget_usd`, ...), `is_error`, `num_turns`, `total_cost_usd`, `session_id`, `result`. Also `env` (merged on top of the process environment). | CC/agent-sdk/python | Small: 11.1 should add `disallowed_tools` (network tools, git writes) because `allowed_tools` alone does not restrict. |
| `setting_sources` | Omitted/`None` = `user`, `project` and `local` (same as the CLI); `[]` = none; an explicit list needs `"project"` for the project's `CLAUDE.md`, rules, project `settings.json` and hooks. `~/.claude.json`, managed policy and auto memory are read regardless (set `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` in `env` for isolation). | CC/agent-sdk/claude-code-features | Yes: default already includes `project`. Use the explicit `["project"]` anyway (deterministic, keeps container-level user settings out). |
| Python package and the Claude Code engine | Package `claude-agent-sdk` (0.2.200 at check time). PyPI description: "The Claude Code CLI is automatically bundled with the package - no separate installation required"; wheels are platform-specific (manylinux x86_64/aarch64, macOS arm64, win_amd64); `cli_path` overrides the bundled binary. The docs page only implies this ("the CLI bundled with those SDK versions"). | https://pypi.org/project/claude-agent-sdk/, CC/agent-sdk/python | Partly: no separate Claude Code install in the Dockerfile. `requires_python >=3.10`, while the plugin runs on 3.9+: the container needs Python 3.10 or newer. |
| Amazon Bedrock variables | `CLAUDE_CODE_USE_BEDROCK=1`; `AWS_REGION` (falls back to `AWS_DEFAULT_REGION`, the profile region, then `us-east-1`); credentials via the default AWS SDK chain (the AgentCore execution role works) or `AWS_BEARER_TOKEN_BEDROCK`; optional `ANTHROPIC_BEDROCK_BASE_URL`, `ANTHROPIC_BEDROCK_REGION_PREFIX`. Model aliases unpinned resolve to Claude Code defaults (`opus` → Opus 5.5, `sonnet` → Sonnet 4.5, `haiku` → Haiku 4.5), so pin with `ANTHROPIC_DEFAULT_OPUS_MODEL`, `ANTHROPIC_DEFAULT_SONNET_MODEL`, `ANTHROPIC_DEFAULT_HAIKU_MODEL` (inference-profile IDs such as `us.anthropic.claude-sonnet-4-6`). IAM: `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream`, `bedrock:ListInferenceProfiles`, `bedrock:GetInferenceProfile`. | CC/amazon-bedrock | Adds the model-pinning variables and IAM list; the request field `model` (alias) maps to these pins. |
| `bedrock-agentcore` package, app and entrypoint | `pip install bedrock-agentcore`; `from bedrock_agentcore.runtime import BedrockAgentCoreApp`; `app = BedrockAgentCoreApp()`; `@app.entrypoint` on a function taking the payload (parsed JSON); `app.run()` starts the server. | AWS/runtime-long-run.html (complete example) | No. |
| HTTP port, paths, platform | Host `0.0.0.0`, port `8080` (changeable with `protocolConfiguration.port`), `POST /invocations` (JSON or SSE), `GET /ping` (JSON `{"status": "Healthy" \| "HealthyBusy"}`), optional `/ws`. Platform: **ARM64 by default**, x86_64 on platform version V2. Reserved ports exist (1144, 1514, 1571, 2049, 4317–4318, 8443, 48620, 48640, 53530–53532). Current docs lead with the `agentcore` CLI (`create`, `dev`, `build`, `deploy`, `invoke`). | AWS/runtime-http-protocol-contract.html, AWS/runtime-service-contract.html, AWS/runtime-get-started-cli.html | Yes: the Dockerfile must target `linux/arm64` (or declare x86_64 on platform V2); the README should use the `agentcore` CLI. AWS also recommends enforcing `isinstance(prompt, str)` in the entrypoint (the request schema already does). |
| Session IDs | Header `X-Amzn-Bedrock-AgentCore-Runtime-Session-Id` / parameter `runtimeSessionId`, **33 to 256 characters** (a UUID has 36); the same ID continues the same session and its state; use a UUID or other unique value per user and conversation. | AWS/API_InvokeAgentRuntime.html (APIReference path: `/bedrock-agentcore/latest/APIReference/API_InvokeAgentRuntime.html`), AWS/runtime-invoke-agent.html | Yes: `client.py` must not use short IDs. |
| Maximum duration of a request and of a session | Synchronous request timeout 15 minutes (not adjustable); maximum session lifetime 8 hours (not adjustable by activity); idle timeout default 15 minutes (900 s), configurable 60 to 28,800 s; `HealthyBusy` keeps the session alive until the maximum lifetime. Payload up to 100 MB. [B19 re-check on 2026-12-21: the lifecycle page was read in full and confirms idle timeout default 900 s and `maxLifetime` default 28,800 s, both configurable from 60 s up to 28,800 s for microVM runtimes; runtimes on a capacity provider ("Instances") accept up to 1,209,600 s (14 days); "the session itself can persist beyond this with a new instance provisioned". The quota page is too large for the fetch tool, so the 15-minute request timeout and the 100 MB payload remain from the earlier summary: re-check them before you rely on them.] | AWS/bedrock-agentcore-limits.html, AWS/runtime-lifecycle-settings.html, AWS/runtime-long-run.html | Adds concrete numbers: long skill runs (`implement`, `rebuild`, `extract`) must be resumable because a session ends after 8 hours at the latest. |
| Reporting long-running work as busy | Call `task_id = app.add_async_task("name")` when a task starts and `app.complete_async_task(task_id)` when it ends; the SDK then answers `/ping` with `HealthyBusy`. Alternative: `@app.ping` handler returning `PingStatus.HEALTHY_BUSY` / `PingStatus.HEALTHY`. The entrypoint must not block (blocking it blocks `/ping`; AWS notes sessions end after 15 minutes when the ping thread is blocked): run the Agent SDK in a background thread or asyncio task. Do not set `time_of_last_update` to "now" on every ping. | AWS/runtime-long-run.html, AWS/runtime-http-protocol-contract.html | No (matches the "register as busy and return at once" design); add the non-blocking requirement. |
| boto3 client and operation | `boto3.client("bedrock-agentcore")`, `invoke_agent_runtime(agentRuntimeArn=<arn>, runtimeSessionId=<id>, payload=<bytes>)`, optional `qualifier`, `contentType`, `accept`. Response: `response["contentType"]`, `response["response"]` (streaming body; for `text/event-stream` read lines starting with `data: `). Permission: `bedrock-agentcore:InvokeAgentRuntime`. OAuth-configured runtimes cannot be called through the AWS SDK. Retry `RetryableConflictException` (HTTP 409) with backoff (the SDK does it by default). | AWS/runtime-invoke-agent.html, https://docs.aws.amazon.com/bedrock-agentcore/latest/APIReference/API_InvokeAgentRuntime.html | No. |

Also noted while checking (not part of V9): `claude -p` waits for background subagents at most 10 minutes (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`); the Agent SDK has no such ceiling but the AgentCore session limits above apply. AWS offers an `InvokeAgentRuntimeCommand` operation for running deterministic shell commands (tests, git, builds) in the same session without the model; 11.1 does not use it and calls the `sdd-amber` CLI from `actions.py` instead.
