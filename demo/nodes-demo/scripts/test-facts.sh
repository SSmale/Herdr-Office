#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# ND-019: floor facts published as labels on <floor>-manager; web reads them without ssh execs. Run with the stack up (same COMPOSE_PROJECT_NAME and ports as the stack; DEMO_PORT_1 default 8081).
cd "$(dirname "$0")/.."
. scripts/demo-only.sh
fail=0; ok() { echo "ok:   $1"; }; bad() { echo "FAIL: $1"; fail=1; }
lab() { docker compose exec -T "$1" sh -c "hc get $2 | jq -c .labels"; }
l=$(lab user1 node1/t1)
echo "$l" | grep -q '"repo"' && echo "$l" | grep -q '"reply"' && ok "node1 manager carries repo and reply labels: $l" || bad "labels missing: $l"
# no token / secret in any label of any terminal of any node
all=$(docker compose exec -T user1 sh -c 'hc ls --json; for t in node1/t1 node2/t1; do hc get $t; done')
n=0; for f in read write; do
  tok=$(docker compose exec -T node1 sh -c "cat /etc/herdr-tokens/$f 2>/dev/null" | tr -d '\r\n ')
  [ -n "$tok" ] || continue; n=$((n+1))
  echo "$all" | grep -qF "$tok" && bad "$f token value found in ls/get output"
done
[ $n -gt 0 ] && [ $fail = 0 ] && ok "no token value ($n checked) in ls/get output" || bad "token check ($n tokens read)"
# a person without access sees nothing of the node
docker compose exec -T user2 hc get node1/t1 2>&1 | grep -qi "unknown\|not found\|no such" && ok "user2 cannot read node1 labels" || bad "user2 reads node1"
# a new commit shows within two writer cycles (10 s each)
m="facts$$"
in_alpha() { docker compose exec -T node1 su herdr -c "cd /home/herdr/work/alpha && $1"; }
# soft, and only while the test's own commit is on top: nothing else in the checkout changes
trap 'in_alpha "[ \"\$(git log -1 --format=%s)\" != $m ] || git reset -q --soft HEAD~1"' EXIT
docker compose exec -T node1 su herdr -c "cd /home/herdr/work/alpha && git -c user.name=t -c user.email=t@t commit -q --allow-empty -m $m"
i=0; until lab user1 node1/t1 | grep -q "$m" || [ $i -ge 24 ]; do sleep 2; i=$((i+2)); done
lab user1 node1/t1 | grep -q "$m" && ok "new commit visible in the label within ${i}s" || bad "commit not published"
p=${DEMO_PORT_1:-8081}; i=0; until curl -fs localhost:$p/fragment | grep -q "$m" || [ $i -ge 12 ]; do sleep 2; i=$((i+2)); done
curl -fs localhost:$p/fragment | grep -q "$m" && ok "web page shows it" || bad "web page lacks it"
[ $fail = 0 ] && echo "ALL OK" || { echo FAILED; exit 1; }
