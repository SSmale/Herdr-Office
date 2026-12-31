FROM --platform=$BUILDPLATFORM golang:1.20 AS poller
COPY poller /src
WORKDIR /src
RUN CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -o /poller .

FROM --platform=linux/amd64 debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends openssh-server ca-certificates git curl jq nodejs npm sudo util-linux && rm -rf /var/lib/apt/lists/* \
 && mkdir -p /run/sshd && useradd -m -d /home/herdr -s /bin/bash herdr && passwd -d herdr \
 && sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
# FA-109: the herdr user's whole Claude config (login, .claude.json, settings) lives in /home/herdr/.claude, a named volume per node, so a recreated container keeps the login.
RUN install -d -o herdr -g herdr -m 700 /home/herdr/.claude && echo 'CLAUDE_CONFIG_DIR=/home/herdr/.claude' >> /etc/environment
ENV CLAUDE_CONFIG_DIR=/home/herdr/.claude
COPY vendor/core/herdr-core /usr/local/bin/herdr-core
RUN ln -s herdr-core /usr/local/bin/hc
# No git credentials for the agent user (ND-017): tokens are root-only in /etc/herdr-tokens and used only by agent-git (root, via sudo).
RUN git config --system --add safe.directory '*' \
 && printf 'herdr ALL=(root) NOPASSWD: /usr/local/sbin/agent-git push, /usr/local/sbin/agent-git sync, /usr/local/sbin/agent-git reply-info, /usr/local/sbin/agent-git comment *, /usr/local/sbin/agent-git pr-open *\n' > /etc/sudoers.d/agent && printf 'Defaults:herdr env_keep += "AGENT_ROLE"\n' >> /etc/sudoers.d/agent && chmod 440 /etc/sudoers.d/agent
# Real floor manager agent (ND-008); used only when ANTHROPIC_API_KEY is given at start.
RUN npm install -g @anthropic-ai/claude-code
COPY --from=poller /poller /usr/local/bin/poller
COPY docker/node/gitea-comment docker/node/last-comment docker/node/manager-agent /usr/local/bin/
COPY docker/node/repo-info docker/node/reply-info docker/node/publish-facts docker/node/herdr-observe-only docker/node/agent-push docker/node/agent-pr docker/node/agent-sync docker/node/agent-commit docker/node/agent-mv docker/node/agent-rm docker/node/agent-status docker/node/agent-switch docker/node/agent-merge docker/node/repo-log docker/node/repo-show docker/node/repo-diff /usr/local/bin/
COPY docker/node/agent-git /usr/local/sbin/agent-git
RUN mkdir -p /usr/local/lib
COPY docker/node/agent-env.sh /usr/local/lib/agent-env.sh
COPY docker/node/dummy-agent.sh /usr/local/bin/dummy-agent
COPY docker/node/entrypoint.sh /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
