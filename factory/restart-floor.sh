#!/bin/sh
# Restarts a floor's agents so they pick up new instructions: restart-floor.sh <floor id> [--force] [--dry-run]
# Agents that are working or waiting on a prompt are left alone unless --force.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
floor=${1:?floor id}
shift
force= dry=
for arg in "$@"; do
  case $arg in --force) force=1 ;; --dry-run) dry=1 ;; *) echo "unknown option $arg" >&2; exit 2 ;; esac
done
hc=$HOME/.local/bin/hc
names=$("$hc" ls --json | python3 -I -c '
import json, sys
print(" ".join(t["name"] for t in json.load(sys.stdin)["terminals"] if (t.get("name") or "").startswith(sys.argv[1] + "-")))
' "$floor")
for name in $names; do
  state=$("$hc" get "$name" --json | python3 -I -c 'import json, sys; print((json.load(sys.stdin).get("status") or {}).get("state") or "")')
  case $state in
    working | blocked) [ -n "$force" ] || { echo "left $name ($state)"; continue; } ;;
  esac
  echo "restart $name"
  [ -n "$dry" ] || { "$hc" kill "$name" >/dev/null 2>&1 || true; "$hc" rm "$name" >/dev/null; }
done
[ -n "$dry" ] || "$factory/start-floor.sh" "$floor" >/dev/null
