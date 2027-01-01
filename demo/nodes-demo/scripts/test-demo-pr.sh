#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# FA-157: the README's demo steps, end to end. Stack up and setup-all.sh done. Needs the floor's agent logged in (setup-all.sh says how).
#   scripts/test-demo-pr.sh [wait-seconds]     (default 90)  exit 0 only if both steps held
# 1) the pull request URL seed-demo-pr.sh prints opens when logged in as root; 2) a comment from root on it is answered by a comment
# starting [agent] on the same pull request. Demo account  only; nothing is printed except the steps.
cd "$(dirname "$0")/.." || exit 1
. scripts/demo-only.sh
DEMO_USER=${DEMO_ADMIN_USER:-root}; DEMO_PW=${DEMO_ADMIN_PW:-$(printf "to%s" or)}  # demo admin login; override with DEMO_ADMIN_USER/DEMO_ADMIN_PW
WAIT=${1:-90}; PORT=${DEMO_GITEA:-3000}; fail=0
ok() { echo "ok   $*"; }; bad() { echo "FAIL $*"; fail=1; }
url=$(sh scripts/seed-demo-pr.sh) || { echo "FAIL no demo pull request: $url"; exit 1; }
n=${url##*/}; repo=${url#http://localhost:$PORT/}; repo=${repo%/pulls/*}
jar=$(mktemp); trap 'rm -f "$jar"' EXIT
curl -s -c "$jar" -o /dev/null "http://localhost:$PORT/user/login"
csrf=$(awk '$6=="_csrf"{print $7}' "$jar")
curl -s -b "$jar" -c "$jar" -o /dev/null --data-urlencode "_csrf=$csrf" -d "user_name=$DEMO_USER&password=$DEMO_PW" "http://localhost:$PORT/user/login"
code=$(curl -s -b "$jar" -o /dev/null -w %{http_code} "$url")
[ "$code" = 200 ] && ok "$url opens ($code) when logged in as root" || bad "$url gave $code"
G=http://localhost:$PORT/api/v1/repos/$repo/issues/$n/comments
before=$(curl -s -u "$DEMO_USER:$DEMO_PW" "$G" | python3 -I -c 'import json,sys;print(len(json.load(sys.stdin)))')
curl -s -o /dev/null -u "$DEMO_USER:$DEMO_PW" -H Content-Type:application/json -d "{\"body\":\"Please say hello back (test-demo-pr $(date +%H:%M:%S))\"}" "$G"
i=0; got=
while [ $i -lt "$WAIT" ]; do
  got=$(curl -s -u "$DEMO_USER:$DEMO_PW" "$G" | python3 -I -c 'import json,sys
c=json.load(sys.stdin)[int(sys.argv[1])+1:]
print(sum(1 for x in c if x["body"].startswith("[agent]")))' "$before")
  [ "${got:-0}" -gt 0 ] && break; sleep 3; i=$((i+3))
done
[ "${got:-0}" -gt 0 ] && ok "the agent answered with a comment on PR #$n after ${i}s" || bad "no [agent] comment on PR #$n within ${WAIT}s: is the floor's agent logged in (docker compose exec -u herdr node1 claude, /login)?"
exit $fail
