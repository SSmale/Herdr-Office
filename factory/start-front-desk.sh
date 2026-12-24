#!/bin/sh
# Starts the front desk: the one chat that shows the floors' questions as boxes in the Claude app.
# It loads no plugins, connectors or other tools, and runs on Haiku: it only passes questions on.
# Only the timer messages it: a message sent while a box is open would answer it.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
exec "$HOME/.local/bin/hc" run --bg --no-parent --name front-desk --cwd "$(dirname "$factory")" \
  sh "$factory/gateway-env.sh" sh "$factory/gh-env.sh" front-desk claude --remote-control front-desk --name front-desk --model haiku --permission-mode auto \
  --settings "$factory/front-desk-hooks.json" \
  --tools Bash,AskUserQuestion --strict-mcp-config --setting-sources project,local \
  --allowedTools "Bash(python3 -I $factory/desk.py:*)" --append-system-prompt "$(sed "s|__REPO__|$(dirname "$factory")|g" "$factory/roles/front-desk.md")"
