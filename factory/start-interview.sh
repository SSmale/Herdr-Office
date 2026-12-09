#!/bin/sh
# Starts (or finds) the agent that interviews you for factory/my/profile.md, and prints its terminal's address.
# The panel shows that terminal; it is also in the Claude app as "interviewer" if you are away from the Mac.
# It has no shell, and may write only the profile without asking you.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
hc=$HOME/.local/bin/hc
mkdir -p "$factory/my"
if ! "$hc" get interviewer --json 2>/dev/null | grep -q '"state":"live"'; then
  "$hc" rm interviewer >/dev/null 2>&1 || true
  "$hc" run --bg --no-parent --name interviewer --cwd "$factory/my" \
    claude --remote-control interviewer --name interviewer --model sonnet --effort low --permission-mode default \
    --tools Read,Write,Edit,AskUserQuestion --strict-mcp-config --setting-sources project,local \
    --allowedTools "Edit(/$factory/my/profile.md)" \
    --append-system-prompt "$(sed "s|__REPO__|$(dirname "$factory")|g" "$factory/roles/interviewer.md")" \
    "Start the interview." >/dev/null
fi
"$hc" get interviewer --json | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["address"])'
