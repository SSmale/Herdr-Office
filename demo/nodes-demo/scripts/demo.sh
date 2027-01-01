#!/bin/sh
# Floor demo in one command: build and start the stack, wait until both web views show their floors, print the URLs.
#   scripts/demo.sh             start (a running node is left alone)
#   scripts/demo.sh down [-v]   stop; -v also forgets keys, logins, checkouts and Gitea data
set -eu
cd "$(dirname "$0")/.."
. scripts/not-floors.sh
# Compose project and host ports (FA-158): DEMO_PROJECT (default nodes-demo) and the ports are set by demo-env.sh;
# override a port with DEMO_PORT_1/2 web views, DEMO_VNC_1/2 noVNC, DEMO_GITEA. A test run uses scripts/qa-demo.sh instead.
. scripts/demo-env.sh
. scripts/stacks.sh
die() { echo "demo: $*" >&2; exit 1; }
if [ "$COMPOSE_PROJECT_NAME" = nodes-demo ]; then
  ! old_copies || die "nodes-demo still holds the old copies of your real floors. Once nodes-floors works, remove them: $REMOVE_OLD"
fi
case ${1:-up} in
  up) exec sh scripts/stack-up.sh ;;
  down)
    if [ "$COMPOSE_PROJECT_NAME" = nodes-demo ] && unmoved; then die "the real floors still run in this stack: move them first with scripts/floors.sh move"; fi
    shift; exec docker compose down "$@" ;;
  *) echo "usage: scripts/demo.sh [up|down [-v]]" >&2; exit 2 ;;
esac
