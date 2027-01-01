#!/bin/sh
# FA-158: how QA (or anyone testing from a worktree) runs the demo without touching the human's stack.
#   DEMO_PROJECT=qa-x scripts/qa-demo.sh up|down|ps
# Own compose project (own containers, volumes, network) and own host ports (see demo-env.sh). Refuses the default project, so it can
# never recreate the human's stack. `down` removes only this project's containers and volumes. DEMO_DRY_RUN=1 prints the command.
set -eu
cd "$(dirname "$0")/.."
. scripts/not-floors.sh
[ -n "${DEMO_PROJECT:-}" ] && [ "$DEMO_PROJECT" != nodes-demo ] || { echo "qa-demo: set DEMO_PROJECT=<name> other than nodes-demo (that one is the human's stack)" >&2; exit 2; }
. scripts/demo-env.sh
case ${1:-} in
  up) cmd="up -d --build" ;;
  down) cmd="down -v" ;;
  ps) cmd="ps" ;;
  *) echo "usage: DEMO_PROJECT=<name> scripts/qa-demo.sh up|down|ps" >&2; exit 2 ;;
esac
if [ -n "${DEMO_DRY_RUN:-}" ]; then echo "docker compose -p $DEMO_PROJECT $cmd"; exit 0; fi
# shellcheck disable=SC2086
exec docker compose -p "$DEMO_PROJECT" $cmd
