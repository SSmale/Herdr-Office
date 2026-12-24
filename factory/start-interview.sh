#!/bin/sh
# Starts (or finds) the agent that interviews you for factory/my/profile.md, and prints its terminal's address.
# With a floor id, it interviews you for that floor's product page (factory/my/briefs/<floor>.md) instead.
# The panel shows that terminal; it is also in the Claude app as "interviewer" if you are away from the Mac.
# It has no shell, and may write only that one file without asking you.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
hc=$HOME/.local/bin/hc
floor=${1:-}
case $floor in *[!a-z0-9-]*) echo "not a floor id: $floor" >&2; exit 1 ;; esac
mkdir -p "$factory/my"
if [ -n "$floor" ]; then
  name=interviewer-$floor
  file=$factory/my/briefs/$floor.md
  mkdir -p "$factory/my/briefs"
  python3 -I "$factory/proxy.py" seed "$floor" >/dev/null 2>&1 || true # a page that exists is kept
  start="Start the product page interview for $floor."
else
  name=interviewer
  file=$factory/my/profile.md
  start="Start the interview."
fi
if ! "$hc" get "$name" --json 2>/dev/null | grep -q '"state":"live"'; then
  "$hc" rm "$name" >/dev/null 2>&1 || true
  "$hc" run --bg --no-parent --name "$name" --cwd "$factory/my" \
    sh "$factory/gateway-env.sh" sh "$factory/gh-env.sh" "$name" claude --remote-control "$name" --name "$name" --model sonnet --effort low --permission-mode default \
    --tools Read,Write,Edit,AskUserQuestion --strict-mcp-config --setting-sources project,local \
    --allowedTools "Edit(/$file)" \
    --append-system-prompt "$(sed "s|__REPO__|$(dirname "$factory")|g" "$factory/roles/interviewer.md")" \
    "$start" >/dev/null
fi
"$hc" get "$name" --json | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["address"])'
