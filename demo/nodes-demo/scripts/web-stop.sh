#!/bin/sh
# Stops only the web views (nodesweb in user1/user2, DEMO_PORT_1/2 on the host); nodes, Gitea, the users' Herdr app and noVNC keep running.
# The supervisor loop in docker/user/entrypoint.sh honours the flag /tmp/web-stopped. Exit 0 if already stopped. Undo: scripts/web-start.sh.
cd "$(dirname "$0")/.."
# run by hand it picks and refuses a stack as demo.sh does; setup-all.sh and stack-up.sh say STACK_CALL=1 and have chosen already
[ "${STACK_CALL:-}" = 1 ] || . scripts/demo-only.sh
for u in user1 user2; do
  docker compose exec -T "$u" sh -c 'touch /tmp/web-stopped' 2>/dev/null || echo "$u: not running (nothing to stop)"
done
i=0; while [ $i -lt 10 ]; do
  alive=0; for u in user1 user2; do docker compose exec -T "$u" sh -c 'pgrep -x nodesweb >/dev/null' 2>/dev/null && alive=1; done
  [ $alive = 0 ] && break; sleep 1; i=$((i+1))
done
[ $alive = 0 ] && echo "web views stopped (scripts/web-start.sh brings them back)" || echo "nodesweb still running after 10 s" >&2
exit 0
