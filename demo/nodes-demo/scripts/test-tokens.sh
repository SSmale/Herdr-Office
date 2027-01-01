#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# ND-014: proves the token rules on a running stack (same DOCKER_CONTEXT / COMPOSE_PROJECT_NAME / DEMO_GITEA as the stack).
# Defaults (ND-022): replies on for all floors; gamma is expected off only when the stack runs with DEMO_REPLIES_GAMMA=off (the off-path tests need that). Posts one test comment on an issue of factory/alpha (ND-021). Tokens are never printed.
cd "$(dirname "$0")/.."
. scripts/demo-only.sh
G=http://localhost:${DEMO_GITEA:-3000}/api/v1
fail=0
ok()  { echo "ok:   $1"; }
bad() { echo "FAIL: $1"; fail=1; }
n() { node=$1; shift; docker compose exec -T "$node" su herdr -c "$*"; }
code() { curl -s -o /dev/null -w '%{http_code}' "$@"; }
# ND-021: floors use factory/<floor> (no seed PR there): an issue "ND-021 test" is created once per repo to comment on
issue() { i=$(curl -s -u root:toor "$G/repos/factory/$1/issues?state=all&type=issues&limit=50" | jq -r '[.[]|select(.title=="ND-021 test")][0].number // empty')
  [ -n "$i" ] || i=$(curl -s -u root:toor -H Content-Type:application/json -d '{"title":"ND-021 test"}' "$G/repos/factory/$1/issues" | jq -r .number); echo "$i"; }
IA=$(issue alpha); IB=$(issue beta); IG=$(issue gamma)
count() { curl -s -u root:toor "$G/repos/factory/$1/issues/$2/comments" | jq length; }
tok() { docker compose exec -T "$1" cat /etc/herdr-tokens/$2; }
rt1=$(tok node1 read); wt1=$(tok node1 write)
[ -n "$rt1" ] && [ -n "$wt1" ] && ok "node1 (alpha, replies on) holds a read and a write token" || bad "node1 tokens missing"
G_ON=${DEMO_REPLIES_GAMMA:-on}
docker compose exec -T node2 test -s /etc/herdr-tokens/write && ok "node2 (beta, replies on) holds a write token" || bad "node2 has no write token"
if [ "$G_ON" = off ]; then docker compose exec -T node3 test ! -s /etc/herdr-tokens/write && ok "node3 (gamma, replies off) has no write token" || bad "node3 has a write token"
else docker compose exec -T node3 test -s /etc/herdr-tokens/write && ok "node3 (gamma, replies on) holds a write token" || bad "node3 has no write token"; fi
n node1 'cat /tokens/read /etc/herdr-tokens/read /etc/herdr-tokens/write' >/dev/null 2>&1 && bad "the agent user can read a token file" || ok "the agent user cannot read the token volume or token files"
# read token reads, cannot write
[ "$(code -H "Authorization: token $rt1" "$G/repos/factory/alpha/issues/$IA/comments")" = 200 ] && ok "read token reads alpha PR comments" || bad "read token cannot read"
c=$(code -H "Authorization: token $rt1" -H Content-Type:application/json -d '{"body":"x"}' "$G/repos/factory/alpha/issues/$IA/comments")
[ "$c" = 403 ] || [ "$c" = 401 ] && ok "read token cannot comment ($c)" || bad "read token could comment ($c)"
# reply on alpha: as person1, [agent] prefix
b=$(count alpha $IA)
out=$(n node1 "FLOOR=alpha gitea-comment $IA 'token test'" 2>&1); echo "$out" | grep -q "as person1" && ok "alpha reply: $out" || bad "alpha reply failed: $out"
last=$(curl -s -u root:toor "$G/repos/factory/alpha/issues/$IA/comments" | jq -r '.[-1] | "\(.user.login)|\(.body)"')
[ "$last" = "person1|[agent] token test" ] && ok "author person1, body starts [agent]" || bad "last comment: $last"
# beta replies as person1; gamma as person2, or is refused when it is off
out=$(n node2 "FLOOR=beta gitea-comment $IB 'token test'" 2>&1); echo "$out" | grep -q "as person1" && ok "beta reply: $out" || bad "beta reply failed: $out"
if [ "$G_ON" = off ]; then
  b=$(count gamma $IG); out=$(n node3 "FLOOR=gamma gitea-comment $IG nope" 2>&1); a=$(count gamma $IG)
  [ "$a" = "$b" ] && echo "$out" | grep -q "replies are off" && ok "gamma cannot reply: $out" || bad "gamma: $out ($b -> $a)"
else
  out=$(n node3 "FLOOR=gamma gitea-comment $IG 'token test'" 2>&1); echo "$out" | grep -q "as person2" && ok "gamma reply: $out" || bad "gamma reply failed: $out"
fi
# a person's token cannot write to a floor they do not hold
c=$(code -H "Authorization: token $wt1" -H Content-Type:application/json -d '{"body":"x"}' "$G/repos/factory/gamma/issues/$IG/comments")
[ "$c" = 404 ] || [ "$c" = 403 ] && ok "person1's write token cannot reach gamma ($c)" || bad "person1 token reached gamma ($c)"
# tokens appear nowhere in logs, work trees or this repo
leak=0
for t in "$rt1" "$wt1"; do
  docker compose logs 2>&1 | grep -qF "$t" && leak=1
  git grep -qF "$t" 2>/dev/null && leak=1
  for node in node1 node2 node3; do docker compose exec -T $node sh -c 'grep -rlF "$0" /home/herdr/work /var/log/poller.log /home/herdr/.poller 2>/dev/null' "$t" | grep -q . && leak=1; done
done
[ $leak = 0 ] && ok "tokens not found in compose logs, repo, work trees, poller log" || bad "token leaked"
[ $fail = 0 ] && echo "ALL OK" || { echo FAILED; exit 1; }
