#!/bin/sh
# ND-015: who sees which floor? One read-only report: person x node x floor x tier (control | observe).
# Source of truth: each node's ~herdr/.ssh/authorized_keys (a key line with a forced command = observe, else control),
# key blobs matched to people via the key files in /keys, floors from the node's own `hc ls` (terminals named <floor>-<role>).
# Read-only: the only commands sent to a node are `cat` of key files and `hc ls`.
# Run from the repo root with the stack up (same DOCKER_CONTEXT / COMPOSE_PROJECT_NAME). DEMO_NODES overrides the node list.
set -eu
cd "$(dirname "$0")/.."
DOCKER=${DOCKER:-docker}
nodes=${DEMO_NODES:-node1 node2 node3}
x() { n=$1; shift; $DOCKER compose exec -T "$n" "$@"; }
first=${nodes%% *}
people=$(x "$first" sh -c 'for f in /keys/*.pub; do b=${f##*/}; echo "${b%.pub} $(cut -d" " -f2 "$f")"; done')
# ND-020: the human's own key (DEMO_HUMAN_KEY, text or file) is listed as "human" when given.
hk=${DEMO_HUMAN_KEY:-}; [ -f "$hk" ] && hk=$(cat "$hk")
[ -n "$hk" ] && people=$(printf '%s\nhuman %s' "$people" "$(echo "$hk" | cut -d" " -f2)")
printf '%-8s %-6s %-8s %s\n' PERSON NODE FLOOR TIER
for n in $nodes; do
  keys=$(x "$n" cat /home/herdr/.ssh/authorized_keys)
  floors=$(x "$n" su herdr -c 'hc ls' | jq -r '.terminals[].name // empty' | sed -n 's/^\([^-]*\)-.*/\1/p' | sort -u)
  printf '%s\n' "$keys" | PEOPLE="$people" FLOORS="$floors" awk -v node="$n" '
    BEGIN { np = split(ENVIRON["PEOPLE"], P, "\n"); for (i = 1; i <= np; i++) { split(P[i], a, " "); who[a[2]] = a[1] }
            nf = split(ENVIRON["FLOORS"], F, "\n") }
    NF == 0 { next }
    { tier = ($0 ~ /^command=/) ? "observe" : "control"
      blob = ""; for (i = 1; i <= NF; i++) if ($i ~ /^AAAA/) { blob = $i; break }
      p = (blob in who) ? who[blob] : "unknown-key"
      for (i = 1; i <= nf; i++) printf "%-8s %-6s %-8s %s\n", p, node, F[i], tier }' | sort
done | sort -k1,1 -k2,2 -k3,3 | awk 'NR==1 && /^PERSON/ {print; next} {print}'
