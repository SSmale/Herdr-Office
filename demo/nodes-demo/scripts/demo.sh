#!/bin/sh
# Floor demo in one command: build and start the stack, wait until both web views show their floors, print the URLs.
set -eu
cd "$(dirname "$0")/.."
# Host ports (override: DEMO_PORT_1/2 web views, DEMO_VNC_1/2 noVNC, DEMO_GITEA); exported for docker compose.
export DEMO_PORT_1=${DEMO_PORT_1:-8081} DEMO_PORT_2=${DEMO_PORT_2:-8082}
export DEMO_VNC_1=${DEMO_VNC_1:-6081} DEMO_VNC_2=${DEMO_VNC_2:-6082} DEMO_GITEA=${DEMO_GITEA:-3000}
# DEMO_HUMAN_KEY (ND-020): your public key as a file path or the key text, from the environment or from .env; empty = no extra key on the nodes.
# (Never export it empty: the shell would then override the value in .env for docker compose.)
if [ -z "${DEMO_HUMAN_KEY:-}" ] && [ -f .env ]; then DEMO_HUMAN_KEY=$(sed -n 's/^DEMO_HUMAN_KEY=//p' .env | tail -1 | sed 's/^"\(.*\)"$/\1/'); fi
if [ -n "${DEMO_HUMAN_KEY:-}" ] && [ -f "$DEMO_HUMAN_KEY" ]; then DEMO_HUMAN_KEY=$(cat "$DEMO_HUMAN_KEY"); fi
if [ -n "${DEMO_HUMAN_KEY:-}" ]; then export DEMO_HUMAN_KEY; else unset DEMO_HUMAN_KEY; fi
if [ ! -x vendor/core/herdr-core ]; then # fetch the binaries from DEMO_TARBALLS (default ~/Downloads)
  src=${DEMO_TARBALLS:-$HOME/Downloads}
  for f in herdr-app herdr-core; do
    [ -f "$src/$f-linux-x86_64.tar.gz" ] || { echo "vendor/ missing and $src/$f-linux-x86_64.tar.gz not found: put both Herdr tarballs there (or set DEMO_TARBALLS=<folder>)" >&2; exit 1; }
  done
  sh scripts/fetch-binaries.sh "$src"
fi
docker compose up -d --build
sh scripts/web-start.sh >/dev/null 2>&1 || true # a web-stop.sh from an earlier run must not keep the pages down
wait_for() { # url, text that must be in the page
  i=0
  until curl -fs "$1/fragment" 2>/dev/null | grep -q "$2"; do
    i=$((i+1)); [ $i -gt 120 ] && { echo "FAILED: $1 never showed $2 (empty page or no reply); see: docker compose logs user1 user2" >&2; exit 1; }
    sleep 3
  done
}
echo "waiting for the floors ..."
wait_for http://localhost:$DEMO_PORT_1 "alpha-dev"; wait_for http://localhost:$DEMO_PORT_1 "beta-dev"
wait_for http://localhost:$DEMO_PORT_2 "beta-dev";  wait_for http://localhost:$DEMO_PORT_2 "gamma-dev"
echo
echo "User 1 (alpha + beta):  http://localhost:$DEMO_PORT_1"
echo "User 2 (beta + gamma):  http://localhost:$DEMO_PORT_2"
echo "Gitea:                 http://localhost:$DEMO_GITEA"
