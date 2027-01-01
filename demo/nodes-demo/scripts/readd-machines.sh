#!/bin/sh
# FA-116: run on YOUR computer after `docker compose up -d --build`: a rebuilt node has a new core id, so the panel's entry for it is
# stale. Forgets each demo1..3 entry that is not connected, then adds it again (add-to-my-app.sh reads the new id from the node).
# Safe to run twice: a connected entry is left alone. Usage: scripts/readd-machines.sh [private-key (default ~/.ssh/herdr-demo)]
set -eu
here=$(cd "$(dirname "$0")" && pwd)
key=${1:-$HOME/.ssh/herdr-demo}
case $key in /*) ;; *) key=$PWD/$key ;; esac
cd "$here/.."
. scripts/demo-only.sh
HC=${HC:-hc}
for n in demo1 demo2 demo3; do
  st=$($HC machine ls --json | jq -r --arg n "$n" '.machines[]|select(.name==$n)|.state')
  if [ -n "$st" ] && [ "$st" != connected ]; then
    $HC machine rm "$n" >/dev/null && echo "machine $n was $st: forgotten"
  fi
done
exec sh "$here/add-to-my-app.sh" "$key"
