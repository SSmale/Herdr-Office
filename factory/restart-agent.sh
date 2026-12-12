#!/bin/sh
# Restarts the building manager or the caretaker: restart-agent.sh building-manager|building-care
# It detaches first, so an agent may restart itself (killing the caller used to stop the start that should follow),
# then it waits until the new agent is listed as live. Prints what it did to factory/state/restart-agent.log.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
name=${1:?building-manager or building-care}
case $name in building-manager) start=start-building-manager.sh ;; building-care) start=start-caretaker.sh ;;
  *) echo "only building-manager or building-care" >&2; exit 2 ;; esac
if [ -z "${RESTART_DETACHED:-}" ]; then
  RESTART_DETACHED=1 nohup "$0" "$name" >/dev/null 2>&1 </dev/null &
  echo "restarting $name; see factory/state/restart-agent.log"
  exit 0
fi
hc=$HOME/.local/bin/hc
log=$factory/state/restart-agent.log
mkdir -p "$factory/state"
say() { echo "$(date '+%F %T') $name: $*" >> "$log"; }
sleep 2
"$hc" kill "$name" >/dev/null 2>&1 || true
"$hc" rm "$name" >/dev/null 2>&1 || true
if "$factory/$start" >>"$log" 2>&1; then
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    sleep 3
    "$hc" get "$name" --json 2>/dev/null | grep -q '"state":"live"' && { say "live"; exit 0; }
  done
  say "started but not live after 30s"; exit 1
fi
say "start failed"; exit 1
