#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# FA-115: after `docker compose restart`, every floor's agents are back in /home/herdr/work/<floor> (origin: that floor's Gitea repo)
# and the poller runs. Run with the stack up; it restarts the nodes, so do not run it while someone is using them.
cd "$(dirname "$0")/.."
. scripts/demo-only.sh
fail=0; ok() { echo "ok:   $1"; }; bad() { echo "FAIL: $1"; fail=1; }
docker compose restart node1 node2 node3 >/dev/null 2>&1 || { echo "compose restart failed"; exit 1; }
for pair in node1:alpha node2:beta node3:gamma; do
  node=${pair%%:*}; floor=${pair##*:}
  i=0; until docker compose exec -T "$node" pgrep poller >/dev/null 2>&1 || [ $i -ge 60 ]; do sleep 2; i=$((i+2)); done
  docker compose exec -T "$node" pgrep poller >/dev/null 2>&1 && ok "$floor: poller runs" || bad "$floor: no poller"
  i=0; until docker compose exec -T "$node" su herdr -c "git -C /home/herdr/work/$floor remote get-url origin" 2>/dev/null | grep -q "gitea:3000/.*/$floor.git" || [ $i -ge 90 ]; do sleep 3; i=$((i+3)); done
  o=$(docker compose exec -T "$node" su herdr -c "git -C /home/herdr/work/$floor remote get-url origin" 2>&1)
  case "$o" in http://gitea:3000/*/$floor.git) ok "$floor: origin $o";; *) bad "$floor: origin '$o'";; esac
  for r in manager dev qa; do
    j=$(docker compose exec -T "$node" su herdr -c "hc get $floor-$r" 2>/dev/null)
    echo "$j" | grep -q "/home/herdr/work/$floor" && ok "$floor-$r starts in /home/herdr/work/$floor" || {
      [ -z "$j" ] && echo "skip: $floor-$r not on this floor" || bad "$floor-$r not in /home/herdr/work/$floor: $j"; }
  done
done
[ $fail = 0 ] && echo "ALL OK" || { echo FAILED; exit 1; }
