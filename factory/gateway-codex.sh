#!/bin/sh
# Runs the Codex CLI as a factory agent, through the model gateway, inside Codex's own sandbox.
#   gateway-codex.sh <floor> <agent> <model> <effort> <instructions file> [codex args...]
# Reads factory/my/gateway.env (the same file as gateway-env.sh; personal, git-ignored): the gateway's address and
# token. Writes the agent's own Codex home under factory/state/ (config and instructions; not shared with ~/.codex).
# The sandbox is the safety layer, as factory/guard.py is for Claude agents: the network is off, so no push, merge or
# deploy; the agent may write only in its own worktree (its starting folder) and its own outbox folder, where its
# reports go. A read-only Codex sandbox would not allow even that, so the reviewers get the same sandbox and their
# role text says they change no code.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
floor=$1 agent=$2 model=$3 effort=$4 instructions=$5
shift 5
file=$factory/my/gateway.env
[ -r "$file" ] || { echo "gateway-codex.sh: no $file: Codex needs the gateway" >&2; exit 1; }
set -a
# shellcheck disable=SC1090
. "$file"
set +a
[ -n "${ANTHROPIC_BASE_URL:-}" ] && [ -n "${ANTHROPIC_AUTH_TOKEN:-}" ] || { echo "gateway-codex.sh: gateway.env lacks ANTHROPIC_BASE_URL or ANTHROPIC_AUTH_TOKEN" >&2; exit 1; }
# agent terminals do not get the shell profile, and node (so codex) comes from nvm
command -v codex >/dev/null 2>&1 || for bin in "$HOME"/.nvm/versions/node/*/bin; do [ ! -x "$bin/codex" ] || PATH=$bin:$PATH; done
command -v codex >/dev/null 2>&1 || { echo "gateway-codex.sh: codex is not installed (npm i -g @openai/codex)" >&2; exit 1; }
home=$factory/state/codex-$agent
mkdir -p "$home"
chmod 700 "$home"
outbox=$factory/state/$floor/outbox-$agent
mkdir -p "$outbox"
cat > "$home/config.toml" <<EOF
model = "$model"
model_reasoning_effort = "${effort:-medium}"
model_provider = "gateway"
approval_policy = "never"
sandbox_mode = "workspace-write"
[sandbox_workspace_write]
network_access = false
writable_roots = ["$outbox"]
[projects."$(pwd -P)"]
trust_level = "trusted"
[model_providers.gateway]
name = "gateway"
base_url = "${ANTHROPIC_BASE_URL%/}/v1"
env_key = "GATEWAY_TOKEN"
wire_api = "responses"
EOF
cp "$instructions" "$home/AGENTS.md"
# the sandboxed agent cannot run hc, so a watcher outside it runs report.py for the reports it writes (codex_outbox.py)
python3 -I "$factory/codex_outbox.py" "$floor" "$agent" &
watcher=$!
trap 'kill "$watcher" 2>/dev/null' EXIT HUP TERM
GATEWAY_TOKEN=$ANTHROPIC_AUTH_TOKEN CODEX_HOME=$home codex "$@"
