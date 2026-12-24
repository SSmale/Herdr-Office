#!/bin/sh
# Starts the building caretaker, who sits on the top floor beside the building manager. Idle until told something.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
"$HOME/.local/bin/hc" get building-care --json 2>/dev/null | grep -q '"state":"live"' && exit 0
"$HOME/.local/bin/hc" run --bg --no-parent --name building-care --cwd "$(dirname "$factory")" \
  sh "$factory/gateway-env.sh" sh "$factory/gh-env.sh" building-care claude --name building-care --model sonnet --permission-mode auto --settings "$factory/claude-hooks.json" \
  --allowedTools "Bash($factory/clean.sh --yes)" "Bash($factory/restart-agent.sh building-manager)" \
  --append-system-prompt "$(sed "s|__REPO__|$(dirname "$factory")|g" "$factory/roles/caretaker.md")"
