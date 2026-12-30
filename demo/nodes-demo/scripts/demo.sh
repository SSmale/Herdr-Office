#!/bin/sh
# Floor demo in one command: build and start the stack, wait until both web views show their floors, print the URLs.
set -eu
cd "$(dirname "$0")/.."
# Compose project and host ports (FA-158): DEMO_PROJECT (default nodes-demo, the human's stack) and the ports are set by demo-env.sh;
# override a port with DEMO_PORT_1/2 web views, DEMO_VNC_1/2 noVNC, DEMO_GITEA. A test run uses scripts/qa-demo.sh instead.
. scripts/demo-env.sh
# DEMO_HUMAN_KEY (ND-020): your public key as a file path or the key text, from the environment or from .env; empty = no extra key on the nodes.
# (Never export it empty: the shell would then override the value in .env for docker compose.)
if [ -z "${DEMO_HUMAN_KEY:-}" ] && [ -f .env ]; then DEMO_HUMAN_KEY=$(sed -n 's/^DEMO_HUMAN_KEY=//p' .env | tail -1 | sed 's/^"\(.*\)"$/\1/'); fi
if [ -n "${DEMO_HUMAN_KEY:-}" ] && [ -f "$DEMO_HUMAN_KEY" ]; then DEMO_HUMAN_KEY=$(cat "$DEMO_HUMAN_KEY"); fi
if [ -n "${DEMO_HUMAN_KEY:-}" ]; then export DEMO_HUMAN_KEY; else unset DEMO_HUMAN_KEY; fi
if [ ! -x vendor/core/herdr-core ]; then # fetch the binaries from DEMO_TARBALLS (default ~/Downloads)
  src=${DEMO_TARBALLS:-$HOME/Downloads} # a tarball not there is downloaded (sha256 checked) by fetch-binaries.sh
  sh scripts/fetch-binaries.sh "$src"
fi
docker compose up -d --build --no-recreate # FA-158: a running node is never recreated here; recreate on purpose with `docker compose up -d --force-recreate`
sh scripts/web-start.sh >/dev/null 2>&1 || true # a web-stop.sh from an earlier run must not keep the pages down
wait_for() { # url, text that must be in the page
  i=0
  case " $dead " in *" $1 "*) return 0 ;; esac
  until curl -fs "$1/fragment" 2>/dev/null | grep -q "$2"; do
    i=$((i+1))
    if [ $i -gt 120 ]; then
      why="$1 never showed $2 (empty page or no reply); see: docker compose logs user1 user2"
      [ -n "${DEMO_WEB_WARN:-}" ] || { echo "FAILED: $why" >&2; exit 1; }
      echo "WARNING: $why" >&2; dead="$dead $1"; return 0
    fi
    sleep 3
  done
}
dead=
echo "waiting for the floors ..."
wait_for http://localhost:$DEMO_PORT_1 "alpha-dev"; wait_for http://localhost:$DEMO_PORT_1 "beta-dev"
wait_for http://localhost:$DEMO_PORT_2 "beta-dev";  wait_for http://localhost:$DEMO_PORT_2 "gamma-dev"
echo
echo "User 1 (alpha + beta):  http://localhost:$DEMO_PORT_1"
echo "User 2 (beta + gamma):  http://localhost:$DEMO_PORT_2"
echo "Gitea:                 http://localhost:$DEMO_GITEA"
