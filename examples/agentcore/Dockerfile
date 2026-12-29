# Build from the plugin's repository root so that the plugin can be copied into the image:
#   docker buildx build --platform linux/arm64 -f examples/agentcore/Dockerfile \
#       --build-arg TOOLCHAIN_PACKAGES="nodejs npm" -t sdd-amber-agent .
# AgentCore Runtime runs ARM64 containers by default; Python 3.10+ is required by claude-agent-sdk.
FROM --platform=linux/arm64 python:3.12-slim

# Toolchain the project's own tests need (apt package names), e.g. "nodejs npm" or "default-jdk-headless".
ARG TOOLCHAIN_PACKAGES=""
# The plugin version this image is built for; the build fails if the plugin's manifest says otherwise.
ARG SDD_AMBER_VERSION=0.2.0

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates ${TOOLCHAIN_PACKAGES} \
    && rm -rf /var/lib/apt/lists/*

# Claude Code itself is bundled in the claude-agent-sdk wheel: no separate install.
COPY examples/agentcore/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# The plugin, copied (not installed from a marketplace) at a pinned version.
COPY .claude-plugin /opt/sdd-amber/.claude-plugin
COPY agents /opt/sdd-amber/agents
COPY bin /opt/sdd-amber/bin
COPY hooks /opt/sdd-amber/hooks
COPY presets /opt/sdd-amber/presets
COPY scripts /opt/sdd-amber/scripts
COPY skills /opt/sdd-amber/skills
COPY templates /opt/sdd-amber/templates
RUN grep -q "\"version\": \"${SDD_AMBER_VERSION}\"" /opt/sdd-amber/.claude-plugin/plugin.json \
    && chmod +x /opt/sdd-amber/bin/sdd-amber

COPY examples/agentcore/agent.py examples/agentcore/actions.py examples/agentcore/contract.py \
     examples/agentcore/exchange.py examples/agentcore/workspace.py examples/agentcore/settings.json /app/
COPY examples/agentcore/schemas /app/schemas

# Non-root user; no credentials in the image. AWS access comes from the runtime's execution role.
RUN useradd --create-home --uid 1000 agent && mkdir -p /workspace && chown agent /workspace
USER agent
WORKDIR /app

# AGENT_ENV lets a project send notifications only from here: "whenEnv": {"AGENT_ENV": "agentcore"}
ENV AGENT_ENV=agentcore \
    CLAUDE_CODE_USE_BEDROCK=1 \
    CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 \
    SDD_AMBER_PLUGIN=/opt/sdd-amber \
    SDD_AMBER_WORKSPACE=git \
    SDD_AMBER_WORK_ROOT=/workspace \
    PYTHONUNBUFFERED=1
# Set at deploy time: AWS_REGION, SDD_AMBER_REPO, and the pinned models
# ANTHROPIC_DEFAULT_SONNET_MODEL / ANTHROPIC_DEFAULT_OPUS_MODEL / ANTHROPIC_DEFAULT_HAIKU_MODEL.

EXPOSE 8080
CMD ["python", "agent.py"]
