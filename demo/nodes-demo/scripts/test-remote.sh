#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# ND-018: remote hc: grant/revoke a key, node restart, observer limit. Starts its OWN stack (project nd018r, own ports) and tears it down.
# KEEP=1 leaves the stack up. Needs vendor/ (see scripts/demo.sh).
cd "$(dirname "$0")/.."
export COMPOSE_PROJECT_NAME=${TEST_PROJECT:-nd018r} DEMO_PORT_1=${TP1:-38081} DEMO_PORT_2=${TP2:-38082} DEMO_VNC_1=${TV1:-36081} DEMO_VNC_2=${TV2:-36082} DEMO_GITEA=${TG:-33000} DEMO_SSH_1=${TS1:-32201} DEMO_SSH_2=${TS2:-32202} DEMO_SSH_3=${TS3:-32203}
. scripts/not-floors.sh
[ "$COMPOSE_PROJECT_NAME" != nodes-demo ] || { echo "refused: this test ends with down -v, never on nodes-demo" >&2; exit 2; }
fail=0
ok()  { echo "ok:   $1"; }
bad() { echo "FAIL: $1"; fail=1; }
down() { [ -n "${KEEP:-}" ] || docker compose down -v >/dev/null 2>&1; }
trap down EXIT
docker compose up -d --build >/dev/null 2>&1 || { echo "FAIL: compose up"; exit 1; }
U() { c=$1; shift; docker compose exec -T "$c" sh -c "$*"; }
state() { U "$1" "hc machine ls --json" 2>/dev/null | jq -r --arg n "$2" '.machines[]|select(.name==$n)|.state'; }
waitstate() { # user node want(connected|gone) seconds
  i=0; while [ $i -lt $4 ]; do
    s=$(state "$1" "$2"); { [ "$3" = gone ] && [ -z "$s" ]; } || [ "$s" = "$3" ] && return 0
    sleep 2; i=$((i+2)); done; return 1; }
waitstate user1 node1 connected 180 && waitstate user2 node3 connected 180 && ok "stack up, user1/node1 and user2/node3 connected" || { bad "stack never connected"; exit 1; }
# 1 grant: user2 gets a key on node1 without restarting anything
[ -z "$(state user2 node1)" ] && ok "user2 has no node1 before the grant" || bad "user2 already has node1"
docker compose exec -T node1 sh -c 'cat /keys/user2.pub >> /home/herdr/.ssh/authorized_keys'
waitstate user2 node1 connected 30 && ok "grant: node1 connected for user2 within 30 s" || bad "grant: node1 not connected within 30 s"
[ "$(U user2 'hc exec --on node1 hostname' 2>&1 | tr -d '\r')" = node1 ] && ok "hc exec --on node1 hostname works" || bad "exec --on node1 after grant"
# 2 revoke
docker compose exec -T node1 sh -c 'k=$(cut -d" " -f2 /keys/user2.pub); grep -vF "$k" /home/herdr/.ssh/authorized_keys > /tmp/ak; cat /tmp/ak > /home/herdr/.ssh/authorized_keys'
waitstate user2 node1 gone 30 && ok "revoke: node1 gone for user2 within 30 s" || bad "revoke: node1 still listed"
U user2 'hc exec --on node1 hostname' 2>&1 | grep -qi "unknown machine" && ok "hc exec --on node1 -> unknown machine" || bad "exec after revoke: $(U user2 'hc exec --on node1 hostname' 2>&1 | tail -1)"
# 3 node restart: entry returns without restarting user1; web page recovers
docker compose restart node2 >/dev/null 2>&1
waitstate user1 node2 connected 120 && ok "restart node2: user1's entry is connected again" || bad "node2 entry: '$(state user1 node2)'"
i=0; until [ "$(U user1 'hc exec --on node2 hostname' 2>&1 | tr -d '\r')" = node2 ] || [ $i -ge 30 ]; do sleep 2; i=$((i+2)); done
[ "$(U user1 'hc exec --on node2 hostname' 2>&1 | tr -d '\r')" = node2 ] && ok "hc exec --on node2 works again" || bad "exec --on node2 after restart"
i=0; until curl -fs "http://localhost:$DEMO_PORT_1/fragment" 2>/dev/null | grep -q beta-dev || [ $i -ge 90 ]; do sleep 3; i=$((i+3)); done
curl -fs "http://localhost:$DEMO_PORT_1/fragment" | grep -q beta-dev && ok "web page of user1 shows beta-dev again" || bad "web page did not recover"
# 4 observer cannot hc machine add
S='ssh -tt -i /root/.ssh/id -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5'
out=$(U user3 "hc machine add --name n2 --via '$S herdr@node2' </dev/null 2>&1"); echo "observer add says: $(echo "$out" | tr -d '\r' | tail -c 200)"
st=$(U user3 'hc machine ls --json' | jq -r '.machines[]|select(.name=="n2")|.state')
r=$(U user3 'hc exec --on n2 hostname 2>&1' | tr -d '\r')
[ "$st" != connected ] && echo "$r" | grep -q "different core answers" && ok "observer: hc machine add never connects ($st); exec says: $r" || bad "observer machine usable? state=$st exec=$r"
U user3 'hc machine rm n2' >/dev/null 2>&1
[ $fail = 0 ] && echo "ALL OK" || { echo "FAILED"; exit 1; }
