#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# ND-002: proves what the read-only observer (user3 on node2) can and cannot do. Run with the stack up (same DOCKER_CONTEXT / COMPOSE_PROJECT_NAME).
cd "$(dirname "$0")/.."
. scripts/demo-only.sh
fail=0
ok()  { echo "ok:   $1"; }
bad() { echo "FAIL: $1"; fail=1; }
S='ssh -tt -i /root/.ssh/id -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5'
u3() { docker compose exec -T user3 sh -c "$*"; }
n2() { docker compose exec -T node2 su herdr -c "$*"; }
T=beta-dev
# 1 list: no command -> terminal list
u3 "$S herdr@node2 </dev/null" | grep -q "$T" && ok "user3 lists node2's terminals" || bad "list"
# 2 observe follows the live output (dummy agent prints every 2-4 s)
out=$(u3 "timeout 8 $S herdr@node2 $T </dev/null" 2>&1)
echo "$out" | grep -q . && ok "attach --observe prints the terminal screen" || bad "observe output empty"
# 3 keystrokes never reach the terminal; size unchanged
sz0=$(n2 "hc get $T" | jq -c '[.cols,.rows]')
m=MARKER$$
(sleep 2; printf "$m\n"; sleep 3) | u3 "timeout 8 $S herdr@node2 $T" >/dev/null 2>&1
sleep 1
n2 "hc read --json $T" | grep -q "$m" && bad "typed marker reached the terminal" || ok "marker typed by user3 is not in hc read $T"
sz1=$(n2 "hc get $T" | jq -c '[.cols,.rows]')
[ "$sz0" = "$sz1" ] && ok "terminal size unchanged $sz1" || bad "size changed $sz0 -> $sz1"
# 4 nothing else runs
for c in 'hostname' 't1;rm -rf x' 'kill t1' '$(hostname)' '../x' '--help' 'hc send t1 hi'; do
  r=$(u3 "$S herdr@node2 '$c' </dev/null" 2>&1)
  echo "$r" | grep -q "refused\|error\|unknown\|not found" && ok "refused: $c" || bad "not refused: $c -> $r"
done
u3 "$S herdr@node2 'hostname' </dev/null" 2>&1 | grep -qx node2 && bad "hostname ran" || ok "hostname did not run as a shell command"
n2 'test -z "$(ls /home/herdr/x 2>/dev/null)"' && ok "no stray file" || bad "stray file"
# 5 no key on node1 / node3
for n in node1 node3; do
  u3 "$S herdr@$n </dev/null" 2>&1 | grep -qi "denied\|permission\|could not resolve\|refused" && ok "$n: no access" || bad "$n: user3 got in?"
done
docker compose exec -T node1 grep -c . /home/herdr/.ssh/authorized_keys | grep -qx 1 && ok "node1 has only user1's key" || bad "node1 keys"
[ $fail = 0 ] && echo "ALL OK" || { echo "FAILED"; exit 1; }
