#!/bin/sh
# FA-157: make sure each demo node's poller is running; start it if not. A comment on a pull request only reaches the agent
# (and so is only answered in Gitea) while it runs. It can die: Go's GC crashes under qemu (lfstack.push), and its loop with it.
#   scripts/ensure-poller.sh [nodes...]     default: node1 node2 node3; prints one line per node; exit 1 if one is still down
# Same command line as docker/node/entrypoint.sh; no GC (GOGC=off, no memory limit: the limit is what triggers the crashing GC).
cd "$(dirname "$0")/.." || exit 1
# run by hand it picks and refuses a stack as demo.sh does; setup-all.sh and stack-up.sh say STACK_CALL=1 and have chosen already
[ "${STACK_CALL:-}" = 1 ] || . scripts/demo-only.sh
nodes=${*:-node1 node2 node3}; fail=0
for n in $nodes; do
  docker compose exec -T "$n" sh -c '
    [ -s /etc/herdr-tokens/read ] || { echo "no read token (not a floor node?)"; exit 2; }
    if pgrep -x poller >/dev/null; then echo "running"; exit 0; fi
    export GOGC=off FLOOR="$FLOOR" REPO="$REPO_PATH" ALLOWED="${COMMENTERS:-root}" GITEA_TOKEN_FILE=/etc/herdr-tokens/read
    setsid sh -c "while :; do poller >>/var/log/poller.log 2>&1; sleep 5; done" </dev/null >/dev/null 2>&1 &
    sleep 3; pgrep -x poller >/dev/null && echo "was down, started" || { echo "could not start: see /var/log/poller.log"; exit 1; }' >/tmp/ep.$$ 2>&1
  rc=$?; echo "$n: $(tail -1 /tmp/ep.$$)"; [ $rc -eq 0 ] || fail=1
done
rm -f /tmp/ep.$$
exit $fail
