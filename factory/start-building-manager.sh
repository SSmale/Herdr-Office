#!/bin/sh
# Starts the building manager in this repository, viewable in the Claude app as building-manager.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
# the Claude app's remote control needs a claude.ai login: factory/my/no-remote-control (any file) leaves it out
remote="--remote-control building-manager"
[ ! -e "$factory/my/no-remote-control" ] || remote=
"$HOME/.local/bin/hc" run --bg --no-parent --name building-manager --cwd "$(dirname "$factory")" \
  sh "$factory/gateway-env.sh" sh "$factory/gh-env.sh" building-manager claude ${remote:+$remote} --name building-manager --model sonnet --permission-mode auto --settings "{\"autoCompactWindow\":150000,\"env\":{\"IMPECCABLE_HOOK_DISABLED\":\"1\"},\"hooks\":{\"UserPromptSubmit\":[{\"hooks\":[{\"type\":\"command\",\"command\":\"sh $factory/note.sh\"}]}]}}" \
  --append-system-prompt "$(sed "s|__REPO__|$(dirname "$factory")|g" "$factory/roles/building-manager.md")" \
  "Read factory/handover.md and the tickets in factory/tickets/ marked priority 1. In at most six lines: what you would do first and what you need from me. Then wait."
