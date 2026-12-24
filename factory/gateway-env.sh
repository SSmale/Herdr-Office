#!/bin/sh
# Runs a command with the model gateway's settings, inside the agent's terminal (hc run does not pass the caller's
# environment on, so the variables set in a shell profile never reach the agents).
#   gateway-env.sh claude ...
# Reads factory/my/gateway.env: `NAME=value` lines (ANTHROPIC_BASE_URL, ANTHROPIC_AUTH_TOKEN, the model names...).
# That file is personal and holds a token: git-ignored (it is under my/) and kept readable by its owner only.
# No file: runs the command unchanged.
set -u
# FA-113: a Claude OAuth token kept in a private file in the home folder (the demo nodes' entrypoint writes it); gateway.env wins.
if [ -s "$HOME/.claude-oauth-token" ] && [ -r "$HOME/.claude-oauth-token" ]; then
  CLAUDE_CODE_OAUTH_TOKEN=$(cat "$HOME/.claude-oauth-token")
  export CLAUDE_CODE_OAUTH_TOKEN
fi
factory=$(cd "$(dirname "$0")" && pwd)
file=$factory/my/gateway.env
if [ -r "$file" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$file"
  set +a
fi
exec "$@"
