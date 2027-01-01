#!/bin/sh
# Counterpart of scripts/web-stop.sh: removes the stop flag; the user containers start nodesweb again (about 10 s under emulation),
# and this waits until both pages answer (DEMO_PORT_1/2, default 8081/8082), up to 60 s.
cd "$(dirname "$0")/.."
# run by hand it picks and refuses a stack as demo.sh does; setup-all.sh and stack-up.sh say STACK_CALL=1 and have chosen already
[ "${STACK_CALL:-}" = 1 ] || . scripts/demo-only.sh
for u in user1 user2; do docker compose exec -T "$u" sh -c 'rm -f /tmp/web-stopped' 2>/dev/null || true; done
for p in ${DEMO_PORT_1:-8081} ${DEMO_PORT_2:-8082}; do
  i=0; until curl -fs -m 3 "http://localhost:$p/fragment" >/dev/null 2>&1; do
    i=$((i+2)); [ $i -gt 60 ] && { echo "web view on :$p did not answer in 60 s" >&2; exit 1; }; sleep 2
  done
done
echo "web views are back"
